import os, lwk

from decimal import Decimal
from typing import Any
from uuid import UUID
from dotenv import load_dotenv

from ..affiliate.repository import AffiliatePayoutRepository
from ..constants import Automation, Liquid
from ..dtos import DeflowExchangeDTO, PaymentDTO
from ..errors import Error
from .interfaces import PaymentProtocol
from .providers.deflowexchange import DeflowExchangeProvider


class PaymentService:

    def __init__(self, repository: PaymentProtocol, provider: DeflowExchangeProvider) -> None:
        self._repository = repository
        self._provider = provider


    def validate_coupon(self, coupon_code: str) -> bool:
        return self._repository.validate_coupon(coupon_code)


    def ensure_user_has_automation_access(self, user_id: UUID) -> bool:
        if self._repository.get_paid_or_processed_invoice(user_id): return True
        if self._repository.has_active_trial(user_id): return True
        return False


    def generate_payment_invoice_pix(self, user_id: UUID, payment: PaymentDTO) -> DeflowExchangeDTO | Error:
        coupon_applied = self._validate_coupon_for_discount(payment.coupon_code)
        amount_in_brl = self._apply_discount(coupon_applied)

        invoice = self._provider.create_deposit_pix(user_id, amount_in_brl, payment)
        if isinstance(invoice, Error): return invoice

        commission_rate = self._repository.get_commission_rate(payment.coupon_code)
        commission_amount = self._calculate_commission(amount_in_brl, commission_rate)
        self._apply_commission_to_invoice(invoice, payment.coupon_code, commission_rate, commission_amount)

        self._repository.save_invoice(user_id, invoice)
        self._repository.publish_event()

        return invoice


    def _calculate_commission(self, amount_in_brl: Decimal, rate: int) -> Decimal:
        return amount_in_brl * Decimal(rate) / Decimal(100)


    def _apply_commission_to_invoice(self, invoice: DeflowExchangeDTO, coupon_code: str, rate: int, commission_amount: Decimal) -> None:
        invoice.coupon = coupon_code
        invoice.affiliate_commission_rate = rate
        invoice.affiliate_commission_amount = commission_amount


    def _validate_coupon_for_discount(self, coupon_code: str) -> bool:
        return bool(coupon_code and self._repository.validate_coupon(coupon_code))


    def _apply_discount(self, coupon_applied: bool) -> Decimal:
        return Automation.DISCOUNT_PRICE_IN_BRL if coupon_applied else Automation.FULL_PRICE_IN_BRL


class AffiliatePayoutService:

    # TECHDEBT - REFACTOR:
    # não faço a menor ideia do que acontece aqui, mas idealmente, deveria ser o pagamento de afiliados.
    # pagamento de afiliados só devem acontecer após 7 dias sem pedido de reembolso, enviando para lq1 do afiliado.

    def __init__(self, affiliate_repository: AffiliatePayoutRepository) -> None:
        self._affiliate_repository = affiliate_repository

    def pay_pending_commissions(self, mainnet: bool = True) -> list[str]:


        """Pays affiliate commissions for invoices PAID for more than 7 days."""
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
