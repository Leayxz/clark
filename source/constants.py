from decimal import Decimal
from enum import Enum


class PaymentStatus(str, Enum):
    ACTIVE_PAYMENT_STATUSES = ("PAID", "PROCESSED")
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
    ALL_ACTIVATED_AUTOMATION = "all_activated_automation"
    AUTOMATION_CONFIGURATION = "automation_configuration"
    AUTOMATION_CREDENTIALS = "automation_credentials"
    THIRTY_DAYS_IN_SECONDS = 60*60*24*30
    DASHBOARD_ACCOUNT_OVERVIEW = "dashboard_account_overview"
    DASHBOARD_OPEN_ORDERS_COUNT = "open_orders_count"
    USER_BALANCE = "user_balance"
    BALANCE_TOTAL = "total_balance"
    BALANCE_AVAILABLE = "total_balance_available"
    BALANCE_EXPOSED = "total_balance_exposed"
    GOAL_TARGET = "goal_target"
    NOTIFIER_TELEGRAM = "notifier_telegram"

class Period:
    TODAY = "today"
    MONTH = "month"
    ALL_TIME = "all_time"

class Automation:
    FULL_PRICE_IN_BRL = Decimal("50") # valor teste
    DISCOUNT_PRICE_IN_BRL = FULL_PRICE_IN_BRL * Decimal("0.9")

class Liquid:
    DEPIX_MAINNET = "02f22f8d9c76ab41661a2729e4752e2c5d1a263012141b86ea98af5472df5189"
    DEPIX_TESTNET = "b61b025cc53a4a6de63c43480defa5e8c4c4e072ef9e0d1b3f2351b6e0610198"

class Exchange:        
    BLOFIN = "blofin"
