import hmac, os, time, lwk, hashlib

from datetime import datetime
from decimal import Decimal
from typing import Any
from dotenv import load_dotenv
from django.utils import timezone

from ..affiliate.repository import AffiliatePayoutRepository
from ..constants import Automation, Liquid, PaymentStatus
from ..configurations import DeflowExchange
from ..dtos import DeflowExchangeDTO, PaymentDTO, DeflowWebhookDTO
from ..errors import Error
from .repository import PaymentRepository
from .providers.deflowexchange import DeflowExchangeProvider


class FounderBenefit:

    def __init__(self, repository: PaymentRepository) -> None:
        self._repository = repository
        self.FOUNDER_USER_LIMIT = 100


    def verify_founder_benefit(self, user_id: str) -> tuple[Decimal, bool] | None:

        founder, founder_expires_at = self._repository.get_founder_information(user_id)

        if founder and self._verify_founder_expiration(founder, founder_expires_at):
            return (Automation.FOUNDER_PRICE, True)

        if self._check_founder_eligibility():
            return (Automation.FOUNDER_PRICE, True)

        return None


    def _verify_founder_expiration(self, founder: bool, founder_expires_at: datetime | None) -> bool:
        return founder and founder_expires_at is not None and founder_expires_at > timezone.now()


    def _check_founder_eligibility(self) -> bool:
        active_founders = self._repository.count_active_founders()
        return active_founders < self.FOUNDER_USER_LIMIT


class PaymentService:

    def __init__(self, repository: PaymentRepository, provider: DeflowExchangeProvider, founder_benefit: FounderBenefit) -> None:
        self._repository = repository
        self._provider = provider
        self._founder_benefit = founder_benefit


    def validate_coupon(self, coupon_code: str) -> bool:
        return self._repository.validate_coupon(coupon_code)


    def ensure_user_has_automation_access(self, user_id: str) -> bool:
        if self._repository.get_paid_or_processed_invoice(user_id): return True
        if self._repository.has_active_trial(user_id): return True
        return False


    def verify_webhook_signature(self, raw_body: bytes, signature_header: str) -> bool:

        if not signature_header or not DeflowExchange.WEBHOOK_SECRET:
            return False

        timestamp, signature = signature_header.split(",")
        timestamp = int(timestamp.split("=")[1])
        received_signature = signature.split("=")[1]

        if abs(int(time.time()) - timestamp) > 300:
            return False

        message = f"{timestamp}.".encode("utf-8") + raw_body
        expected = hmac.new(DeflowExchange.WEBHOOK_SECRET.encode(), message, hashlib.sha256).hexdigest()

        return hmac.compare_digest(expected, received_signature)


    def process_deflow_event(self, webhook: DeflowWebhookDTO, event_id: str) -> None:

        if self._repository.get_webhook_event(event_id):
            return

        # CHECK:
        # confirmar se o webhook.deposit_id é igual ao invoice.deposit_id
        # se for, posso remover essa linha pela busca do invoice
        invoice = self._repository.get_invoice_by_id(webhook.deposit_id)

        if invoice and webhook.event == "deposit.approved":
            if invoice.is_founder: self._repository.update_user_as_founder(invoice.user_id)
            self._repository.update_invoice_status(invoice.deposit_id, PaymentStatus.PAID)
            self._repository.save_webhook_event(event_id, webhook.deposit_id, webhook.event)


    def polling_has_active_payment(self, user_id: str) -> bool:
        return self._repository.get_paid_or_processed_invoice(user_id)


    def generate_payment_invoice_pix(self, user_id: str, payment: PaymentDTO) -> DeflowExchangeDTO | Error:

        if self._repository.get_paid_or_processed_invoice(user_id):
            return Error.PAYMENT_ALREADY_ACTIVE

        automation_price, is_founder = self._founder_benefit.verify_founder_benefit(user_id) or (Automation.FULL_PRICE, False)

        coupon_applied = self._validate_coupon_for_discount(payment.coupon_code)
        amount_in_brl = self._apply_coupon_discount(coupon_applied, automation_price)

        invoice = self._provider.create_deposit_pix(user_id, amount_in_brl, payment)
        if isinstance(invoice, Error): return invoice

        commission_rate = self._repository.get_commission_rate(payment.coupon_code)
        commission_amount = self._calculate_commission(amount_in_brl, commission_rate)

        self._apply_commission_to_invoice(invoice, payment.coupon_code, commission_rate, commission_amount)
        self._repository.save_invoice(user_id, invoice, is_founder)

        return invoice


    def _calculate_commission(self, amount_in_brl: Decimal, rate: int) -> Decimal:
        return amount_in_brl * Decimal(rate) / Decimal(100)


    def _apply_commission_to_invoice(self, invoice: DeflowExchangeDTO, coupon_code: str, rate: int, commission_amount: Decimal) -> None:
        invoice.coupon = coupon_code
        invoice.affiliate_commission_rate = rate
        invoice.affiliate_commission_amount = commission_amount


    def _validate_coupon_for_discount(self, coupon_code: str) -> bool:
        return bool(coupon_code and self._repository.validate_coupon(coupon_code))


    def _apply_coupon_discount(self, coupon_applied: bool, base_price: Decimal) -> Decimal:
        return (base_price * Decimal("0.9")).normalize() if coupon_applied else base_price


class AffiliatePayoutService:

    # TECHDEBT - REFACTOR:
    # não faço a menor ideia do que acontece aqui, mas idealmente, deveria ser o pagamento de afiliados.
    # pagamento de afiliados só devem acontecer após 7 dias sem pedido de reembolso, enviando para lq1 do afiliado.

    def __init__(self, affiliate_repository: AffiliatePayoutRepository) -> None:
        self._affiliate_repository = affiliate_repository

    def pay_pending_commissions(self, mainnet: bool = True) -> list[str]:

        pending = self._affiliate_repository.get_invoices_ready_for_payout()

        if not pending: return []

        txid = self._send_liquid_batch(pending, mainnet=mainnet)

        self._affiliate_repository.mark_commission_paid(txid)

        return [txid]

    def _send_liquid_batch(self, payments: list[tuple[str, str, Decimal]], mainnet: bool = True) -> str:
        network = self._create_network(mainnet)
        signer = self._create_signer(network)
        tx_builder = self._create_tx_builder(network)
        self._add_recipients(tx_builder, payments, mainnet)
        signed_tx = self._sign_transaction(signer, tx_builder)
        return self._broadcast_transaction(network, signed_tx)

    def _create_network(self, mainnet: bool) -> Any:
        return lwk.Network.mainnet() if mainnet else lwk.Network.testnet()

    def _create_signer(self, network: Any) -> Any:
        seed_phrase = self._seed()
        mnemonic = lwk.Mnemonic(seed_phrase)
        return lwk.Signer(mnemonic, network)

    def _create_tx_builder(self, network: Any) -> Any:
        return network.tx_builder()

    def _add_recipients(self, tx_builder: Any, payments: list[tuple[str, str, Decimal]], mainnet: bool) -> None:
        for invoice_id, liquid_address, commission_brl in payments:
            tx_builder.add_recipient(liquid_address, Liquid.DEPIX_MAINNET if mainnet else Liquid.DEPIX_TESTNET, int(commission_brl * Decimal("100000000")))

    def _sign_transaction(self, signer: Any, tx_builder: Any) -> Any:
        return signer.sign(tx_builder)

    def _broadcast_transaction(self, network: Any, signed_tx: Any) -> str:
        return network.broadcast(signed_tx)

    def _seed(self) -> str:
        load_dotenv()
        seed_phrase = os.getenv("LIQUID_SEED")
        if not seed_phrase: raise ValueError("LIQUID_SEED not found in .env")
        return seed_phrase
