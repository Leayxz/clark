from typing import cast
from uuid import UUID

from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .serializers import GoalSerializer, PeriodSerializer
from ..container import dashboard_service
from ..authentication.decorators import authenticated
from ..telemetry.tracing import tracer


@api_view(["GET"])
@authenticated
def overview(request):

    with tracer.start_as_current_span("overview"):
        overview = dashboard_service.overview("lnmarkets", UUID(request.subject))

    return Response({
        "btc_usd_price": overview.btc_usd_price,
        "total_patrimony": overview.total_patrimony,
        "total_margin_exposed": overview.total_margin_exposed,
        "open_orders": overview.open_orders,
        "last_month_profit": overview.last_month_profit,
        "goal_target": overview.goal_target,
        "all_time_profit": overview.all_time_profit,
        "last_operations": overview.last_operations,
        }, status.HTTP_200_OK)


@api_view(["GET"])
@authenticated
def get_sidebar_data(request):

    with tracer.start_as_current_span("get_sidebar_data"):
        exchange = request.query_params.get("exchange", "lnmarkets")
        sidebar = dashboard_service.get_sidebar_data(exchange, UUID(request.subject))

    return Response({
        "last_operation": sidebar.last_operation,
        "status_automation": sidebar.status_automation,
        "status_telegram": sidebar.status_telegram,
        "leverage": sidebar.leverage,
        "percentage_profit": sidebar.percentage_profit,
        "access_status": sidebar.access_status,
        "trial_days_left": sidebar.trial_days_left,
        }, status.HTTP_200_OK)


@api_view(["GET"])
@authenticated
def overview_period(request):

    with tracer.start_as_current_span("overview_period"):
        serializer = PeriodSerializer(data=request.query_params)
        if not serializer.is_valid(): return Response(serializer.errors, status.HTTP_400_BAD_REQUEST)

        period = cast(dict, serializer.validated_data)["period"]
        overview_period = dashboard_service.overview_period("lnmarkets", UUID(request.subject), period)

    return Response({
        "btc_usd_price": overview_period.btc_usd_price,
        "total_profit": overview_period.total_profit,
        "total_operations": overview_period.total_operations,
        "total_fees": overview_period.total_fees,
        }, status.HTTP_200_OK)


@api_view(["PATCH"])
@authenticated
def update_goal_target(request):

    with tracer.start_as_current_span("dashboard_update_goal"):
        serializer = GoalSerializer(data=request.data)
        if not serializer.is_valid(): return Response({"error": "Goal Sats inválido"}, status.HTTP_400_BAD_REQUEST)

        goal_sats = cast(dict, serializer.validated_data)["goal_target"]
        dashboard_service.update_goal("lnmarkets", UUID(request.subject), goal_sats)

        return Response(status=status.HTTP_204_NO_CONTENT)
