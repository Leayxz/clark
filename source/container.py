import redis

from .affiliate.repository import AffiliatePayoutRepository, AffiliateRepository
from .affiliate.service import AffiliateService
from .authentication.repository import AuthenticationRepository
from .authentication.service import AuthService
from .dashboard.repository import DashboardRepository
from .dashboard.service import DashboardService
from .notifier.repository import NotifierRepository
from .notifier.service import NotifierService
from .operations.repository import OperationsRepository
from .operations.service import OperationsService
from .strategy.repository import StrategyRepository
from .strategy.service import StrategyService
from .payment.service import AffiliatePayoutService, FounderBenefit
from .payment.providers.deflowexchange import DeflowExchangeProvider
from .payment.repository import PaymentRepository
from .payment.service import PaymentService
from .constants import Exchange


redis_client = redis.Redis(decode_responses=True, socket_connect_timeout=1, socket_timeout=1)
deflow_provider = DeflowExchangeProvider()

authentication_database = AuthenticationRepository()
authentication_service = AuthService(authentication_database)

payment_repository = PaymentRepository(redis_client)
founder_benefit = FounderBenefit(payment_repository)
payment_service = PaymentService(payment_repository, deflow_provider, founder_benefit)

affiliate_repository = AffiliateRepository()
affiliate_service = AffiliateService(affiliate_repository)

affiliate_payout_repository = AffiliatePayoutRepository()
affiliate_payout_service = AffiliatePayoutService(affiliate_payout_repository)

operations_repository = OperationsRepository(redis_client)
operations_service = OperationsService(operations_repository)

dashboard_repository = DashboardRepository(redis_client)
dashboard_service = DashboardService(dashboard_repository)

notifier_repository = NotifierRepository(redis_client)
notifier_service = NotifierService(notifier_repository)

strategy_repository = StrategyRepository(redis_client, exchange=Exchange.LNMARKETS)
strategy_service = StrategyService(strategy_repository, payment_service)
