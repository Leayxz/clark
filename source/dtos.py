from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from .errors import Error


@dataclass
class AuthDTO:
    email: str
    password: str


@dataclass
class AffiliateDTO:
    liquid_address: str
    coupon: str
    promotion_description: str


@dataclass
class AffiliatePayment:
    date: str
    coupon: str
    amount_brl: Decimal
    commission_brl: Decimal
    status: str


@dataclass
class AffiliateDashboardDTO:
    coupon_code: str
    tier: str
    tier_percentual: int
    total_commissions_brl: Decimal
    paying_users: int
    paying_users_threshold: int
    next_tier: str
    next_tier_percentual: int
    remaining_to_next: Decimal
    payments: list[AffiliatePayment]


@dataclass
class AuthResult:
    subject: str | None = None
    access_token: str | None = None
    refresh_token: str | None = None
    new_access_token: str | None = None
    new_refresh_token: str | None = None
    error: Error | None = None


@dataclass
class DeflowExchangeDTO:
    payment_id: str
    qr_code: str
    amount_brl: Decimal
    status: str
    expires_at: datetime | None = None
    coupon: str = ""
    affiliate_commission_rate: int = 0
    affiliate_commission_amount: Decimal = Decimal("0")


@dataclass
class PaymentDTO:
    coupon_code: str
    payer_tax_number: str


@dataclass
class NotifierDTO:
    telegram_id: str | None = None
    telegram_token: str | None = None


@dataclass
class SidebarStatus:
    last_operation: str
    status_automation: bool
    status_telegram: bool
    leverage: int
    percentage_profit: Decimal | int


@dataclass
class Overview:
    btc_usd_price: Decimal
    total_patrimony: int
    total_margin_exposed: int
    open_orders: int
    goal_target: int
    all_time_profit: Decimal | int
    last_month_profit: Decimal | int
    last_operations: list[dict]


@dataclass
class OverviewPeriod:
    btc_usd_price: Decimal
    total_profit: Decimal | int
    total_operations: int
    total_fees: Decimal | int


@dataclass
class ApiDTO:
    API_KEY: str | None = None
    API_SECRET: str | None = None
    API_PASSPHRASE: str | None = None
    exchange: str | None = None


@dataclass
class CredentialsDTO:
    API_KEY: str
    API_SECRET: str
    API_PASSPHRASE: str | None = None


@dataclass
class ConfigurationDTO:
    margin_usd: int = 1
    leverage: int = 1
    percentage_profit: Decimal = Decimal("0.1")
    buy_variation: Decimal = Decimal("300")
    margin_used: Decimal = Decimal("0")
    last_buy_up: Decimal = Decimal("0")
    last_buy_down: Decimal = Decimal("0")
    total_balance_available: Decimal = Decimal("0")


@dataclass
class AutomationDTO:
    marginUSD: int = 0
    leverage: int = 0
    percentage_profit: Decimal = Decimal("0.000")
    buy_variation: Decimal = Decimal("0")
    last_buy_up: Decimal = Decimal("0")
    last_buy_down: Decimal = Decimal("0")
    exchange: str = ""
    API_KEY: str | None = None
    API_SECRET: str | None = None
    API_PASSPHRASE: str | None = None
    status_automation: bool = False


@dataclass
class AllOpenOrdersDTO:
    order_id: str
    entry_price: Decimal


@dataclass
class BuyOrderDTO:
    order_id: str
    entry_price: Decimal
    margin_used: Decimal


@dataclass
class SellOrderDTO:
    order_id: str
    exit_price: Decimal
    margin_used: Decimal
    profit: Decimal
    total_fees: Decimal
    closed_at: datetime


@dataclass
class OperationsResultDTO:
    today_operations: int
    today_profit: Decimal
    month_operations: int
    month_profit: Decimal
    all_time_operations: int
    all_time_profit: Decimal
    total_balance: Decimal
    total_balance_available: Decimal
    total_balance_exposed: Decimal



@dataclass
class OpenOrderDTO:
    order_id: str
    entry_price: Decimal
    margin_used: Decimal
    opened_at: int = 0


@dataclass
class ClosedOrderDTO:
    user_id: UUID
    order_id: str
    closed_at: datetime
    profit: Decimal
    fees: Decimal
    exit_price: Decimal


@dataclass
class EvaluateParamsDTO:
    user_id: UUID
    credentials: CredentialsDTO
    configuration: ConfigurationDTO
    current_price: Decimal
    open_positions: list[OpenOrderDTO]


@dataclass(frozen=True)
class PositionMode:
    position_mode: str
    multi_position: bool


@dataclass(frozen=True)
class FundingRate:
    rate: Decimal
    funding_time_ms: int


@dataclass(frozen=True)
class FundingFee:
    bill_id: str
    position_id: str
    funding_fee_btc: Decimal
    funding_time_ms: int
    position_size: Decimal


@dataclass(frozen=True)
class PerpFill:
    order_id: str
    side: str
    price: Decimal
    size: Decimal
    fee_btc: Decimal
    fill_pnl_btc: Decimal
    position_id: str
    filled_at_ms: int
