import os
from decimal import Decimal
from typing import Any
from uuid import UUID

import lwk
from dotenv import load_dotenv

from ..affiliate.repository import AffiliatePayoutRepository
from ..constants import Automation
from ..dtos import DeflowExchangeDTO, PaymentDTO
from ..errors import Error
from .gateway import ExchangeGateway
from .interfaces import PaymentProtocol


class PaymentService:

    def __init__(self, repository: PaymentProtocol, gateway: ExchangeGateway) -> None:
        self._repository = repository
        self._gateway = gateway

    def validate_coupon(self, coupon_code: str) -> bool:
        return self._repository.validate_coupon(coupon_code)

    def generate_payment_invoice_pix(self, user_id: UUID, payment: PaymentDTO) -> DeflowExchangeDTO | Error:
        coupon_applied = self._validate_coupon_for_discount(payment.coupon_code)
        amount_in_brl = self._apply_discount(coupon_applied)

        invoice = self._gateway.create_deposit_pix(user_id, amount_in_brl, payment)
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

    DEPIX_MAINNET = "02f22f8d9c76ab41661a2729e4752e2c5d1a263012141b86ea98af5472df5189"
    DEPIX_TESTNET = "b61b025cc53a4a6de63c43480defa5e8c4c4e072ef9e0d1b3f2351b6e0610198"

    def __init__(self, affiliate_repository: AffiliatePayoutRepository) -> None:
        self._affiliate_repository = affiliate_repository

    def pay_pending_commissions(self, mainnet: bool = True) -> list[str]:
        """Pays affiliate commissions for invoices PAID for more than 7 days."""
        pending = self._affiliate_repository.get_invoices_ready_for_payout()
        if not pending:
            return []
        txid = self._send_liquid_batch(pending, mainnet=mainnet)
        self._affiliate_repository.mark_commissions_paid([inv_id for inv_id, _, _ in pending])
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
            tx_builder.add_recipient(liquid_address, self.DEPIX_MAINNET if mainnet else self.DEPIX_TESTNET, int(commission_brl * Decimal("100000000")))

    def _sign_transaction(self, signer: Any, tx_builder: Any) -> Any:
        return signer.sign(tx_builder)

    def _broadcast_transaction(self, network: Any, signed_tx: Any) -> str:
        return network.broadcast(signed_tx)

    def _seed(self) -> str:
        load_dotenv()
        seed_phrase = os.getenv("LIQUID_SEED")
        if not seed_phrase:
            raise ValueError("LIQUID_SEED not found in .env")
        return seed_phrase
