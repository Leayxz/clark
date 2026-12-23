import redis, json

from typing import Any, cast
from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from django.db.models import Sum, Count, Q

from .models import ClosedOrder
from ..constants import CacheKeys, DashboardOverview, Automation
from ..dtos import Overview, OverviewPeriod, SidebarStatus
from ..constants import Period
from ..telemetry.tracing import tracer


class DashboardRepository:

    def __init__(self, client: redis.Redis) -> None:
        self._cache_client = client
        self._THIRTY_DAYS_IN_SECONDS = 60 * 60 * 24 * 30


    def get_overview(self, user_id: str) -> Overview:

        with self._cache_client.pipeline() as pipe:
            pipe.hgetall(f"{DashboardOverview.KEY_DASHBOARD_OVERVIEW}:{user_id}")
            pipe.get(f"{CacheKeys.GOAL_TARGET}:{user_id}")
            pipe.get(f"BTC_USD_PRICE")

            dashboard_data, goal_target, btc_usd_price = cast(tuple[dict[str, str], str | None, str | None], pipe.execute())

        thirty_days_ago = timezone.now() - timedelta(days=30)
        
        last_operations = list(
            ClosedOrder.objects
            .filter(user_id=user_id)
            .order_by("-closed_at")[:10]
        )

        result = (
            ClosedOrder.objects
            .filter(user_id=user_id)
            .aggregate(last_month_profit=Sum("profit", filter=Q(closed_at__gte=thirty_days_ago)), profit=Sum("profit"))
        )

        return Overview(
            btc_usd_price=Decimal(btc_usd_price) if btc_usd_price else Decimal("0"),
            total_patrimony=int(dashboard_data.get(DashboardOverview.TOTAL_BALANCE, "0") or "0"),
            total_margin_exposed=int(dashboard_data.get(DashboardOverview.BALANCE_EXPOSED, "0") or "0"),
            open_orders=int(dashboard_data.get(DashboardOverview.COUNT_OPEN_ORDERS, "0") or "0"),
            all_time_profit=result.get("profit") or 0,
            last_month_profit=result.get("last_month_profit") or 0,
            goal_target=int(goal_target) if goal_target else 0,
            last_operations=[{"tipo": "Venda", "profit": operation.profit, "closed_at": timezone.localtime(operation.closed_at).strftime("%H:%M") if operation.closed_at else None} for operation in last_operations],
        )


    def get_overview_period(self, user_id: str, period: Period) -> OverviewPeriod:

        with tracer.start_as_current_span("repository.get_dashboard_data"):

            btc_usd_price = self._cache_client.get(f"BTC_USD_PRICE") or 0

            filters: dict[str, Any] = {"user_id": user_id}

            if period == Period.TODAY:
                filters["closed_at__gte"] = timezone.localtime().replace(hour=0, minute=0, second=0,microsecond=0)

            elif period == Period.MONTH:
                filters["closed_at__gte"] = timezone.now() - timedelta(days=30)

            result = ClosedOrder.objects.filter(**filters).aggregate(operations=Count("user_id"), profit=Sum("profit"), fees=Sum("total_fees"))

            return OverviewPeriod(
                btc_usd_price=Decimal(f"{btc_usd_price}"),                
                total_profit=result.get("profit") or 0,
                total_operations=result.get("operations") or 0,
                total_fees=result.get("fees") or 0,
            )


    def get_sidebar_data(self, exchange: str, user_id: str) -> SidebarStatus:

        with tracer.start_as_current_span("repository.get_sidebar_data"):

            with self._cache_client.pipeline() as pipe:
                pipe.sismember(f"{Automation.ALL_ACTIVATED_AUTOMATIONS}:{exchange}", str(user_id))
                pipe.get(f"{CacheKeys.NOTIFIER_TELEGRAM}:{user_id}")
                pipe.hgetall(f"{CacheKeys.AUTOMATION_CONFIGURATION}:{exchange}:{user_id}")

                automation, notifier_raw, configuration = cast(tuple[int, bytes | None, dict[str, str]], pipe.execute())

            notifier: dict[str, str] = json.loads(notifier_raw) if notifier_raw else {}

            last_operation = (
                ClosedOrder.objects
                .filter(user_id=user_id)
                .order_by("-closed_at")
                .values_list("closed_at", flat=True)
                .first()
            )

            return SidebarStatus(
                last_operation=timezone.localtime(last_operation).strftime("%H:%M") if last_operation else "",
                status_automation=True if automation else False,
                status_telegram=bool(notifier.get("telegram_id")),
                leverage=int(configuration.get("leverage") or 0),
                percentage_profit=Decimal(configuration.get("percentage_profit") or 0),
            )


    def update_goal_target(self, user_id: str, goal_target: int) -> None:
        self._cache_client.set(f"{CacheKeys.GOAL_TARGET}:{user_id}", str(goal_target), self._THIRTY_DAYS_IN_SECONDS)
