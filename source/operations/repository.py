import redis
from uuid import UUID
from datetime import datetime, timezone, timedelta
from decimal import Decimal, InvalidOperation
from typing import cast

from django.db.models import Sum, Count, Q, Value
from django.db.models.functions import Coalesce

from .interfaces import OperationsProtocol
from ..constants import DashboardOverview
from ..dtos import OperationsResultDTO
from ..dashboard.models import ClosedOrder


class OperationsRepository(OperationsProtocol):

    def __init__(self, cache_client: redis.Redis) -> None:
        self._cache_client = cache_client

    def get_overview(self, user_id: UUID) -> OperationsResultDTO:

            today = datetime.now(timezone.utc).date()
            month_ago = today - timedelta(days=30)

            result = ClosedOrder.objects.filter(user_id=str(user_id)).aggregate(
                today_operations=Count("pk", filter=Q(closed_at__date=today)),
                today_profit=Coalesce(Sum("profit", filter=Q(closed_at__date=today)), Value(0)),
                month_operations=Count("pk", filter=Q(closed_at__date__gte=month_ago)),
                month_profit=Coalesce(Sum("profit", filter=Q(closed_at__date__gte=month_ago)), Value(0)),
                all_time_operations=Count("pk"),
                all_time_profit=Coalesce(Sum("profit"), Value(0)),
            )

            balance = cast(dict[str, str], self._cache_client.hgetall(f"{DashboardOverview.KEY_DASHBOARD_OVERVIEW}:{user_id}"))

            return OperationsResultDTO(
                today_operations=result["today_operations"] or 0,
                today_profit=result["today_profit"] or Decimal("0"),
                month_operations=result["month_operations"] or 0,
                month_profit=result["month_profit"] or Decimal("0"),
                all_time_operations=result["all_time_operations"] or 0,
                all_time_profit=result["all_time_profit"] or Decimal("0"),
                total_balance=int(balance.get(DashboardOverview.TOTAL_BALANCE, 0)),
                balance_available=int(balance.get(DashboardOverview.BALANCE_AVAILABLE, 0)),
                balance_exposed=int(balance.get(DashboardOverview.BALANCE_EXPOSED, 0)),
            )
