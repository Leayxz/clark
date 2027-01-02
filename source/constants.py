from decimal import Decimal
from enum import Enum


class PaymentStatus(str, Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    PROCESSED = "PROCESSED"
    REFUNDED = "REFUNDED"


class AffiliateTier:
    BRONZE = 0
    PRATA = 15
    OURO = 25


class AffiliateCommission:
    BRONZE = 10
    PRATA = 15
    OURO = 25


class CacheKeys:
    # separar CacheKeys e CacheValues
    AUTOMATION_CONFIGURATION = "automation_configuration"
    AUTOMATION_CREDENTIALS = "automation_credentials"
    GOAL_TARGET = "goal_target"
    NOTIFIER_TELEGRAM = "notifier_telegram"


class Period:
    TODAY = "today"
    MONTH = "month"
    ALL_TIME = "all_time"


class Automation:
    FULL_PRICE = Decimal("99.90")
    FOUNDER_PRICE = Decimal("59.90")
    DISCOUNTED_PRICE = (FULL_PRICE * Decimal("0.9")).normalize()
    ALL_ACTIVATED_AUTOMATIONS = "all_activated_automations"


class Liquid:
    DEPIX_MAINNET = "02f22f8d9c76ab41661a2729e4752e2c5d1a263012141b86ea98af5472df5189"
    DEPIX_TESTNET = "b61b025cc53a4a6de63c43480defa5e8c4c4e072ef9e0d1b3f2351b6e0610198"


class Exchange:
    LNMARKETS = "lnmarkets"
    LNM_ROUNDTRIP_TAX = Decimal("0.0020")


class DashboardOverview:
    KEY_DASHBOARD_OVERVIEW = "key_dashboard_overview"
    COUNT_OPEN_ORDERS = "count_open_orders"
    TOTAL_BALANCE = "total_balance"
    BALANCE_AVAILABLE = "balance_available"
    BALANCE_EXPOSED = "balance_exposed"
