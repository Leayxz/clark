from typing import cast, Any

from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view

from ..authentication.decorators import authenticated
from .serializers import ExchangeSerializer, BloFinSerializer, BloFinApiSerializer
from ..container import strategy_service
from ..errors import Error
from ..dtos import ConfigurationDTO, ApiDTO


@api_view(["GET"])
@authenticated
def strategy_dashboard(request):

    exchange = request.query_params["exchange"]
    configuration, credentials, status_automation = strategy_service.get_automation_overview(exchange, request.subject)

    return Response({
        "API_KEY": credentials.API_KEY,
        "API_SECRET": credentials.API_SECRET,
        "API_PASSPHRASE": credentials.API_PASSPHRASE,
        "status_automation": status_automation,
        "margin_usd": configuration.margin_usd,
        "leverage": configuration.leverage,
        "percentage_profit": configuration.percentage_profit,
        "buy_variation": configuration.buy_variation}, status.HTTP_200_OK
    )


@api_view(["POST"])
@authenticated
def enable_automation(request):

    serializer = ExchangeSerializer(data=request.data)
    if not serializer.is_valid(): return Response({"error": Error.INVALID_CREDENTIALS.value}, status.HTTP_400_BAD_REQUEST)    

    exchange = cast(dict[str, str], serializer.validated_data)["exchange"]
    enabled = strategy_service.enable_automation(exchange, request.subject)

    if not enabled:
        return Response({"error": Error.TRIAL_EXPIRED.value}, status.HTTP_402_PAYMENT_REQUIRED)

    return Response(status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
@authenticated
def disable_automation(request):

    serializer = ExchangeSerializer(data=request.data)
    if not serializer.is_valid(): return Response({"error": Error.INVALID_CREDENTIALS.value}, status.HTTP_400_BAD_REQUEST)    

    exchange = cast(dict[str, str], serializer.validated_data)["exchange"]
    strategy_service.disable_automation(exchange, request.subject)

    return Response(status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
@authenticated
def save_configuration(request):

    exchange = request.data["exchange"]
    serializer = BloFinSerializer(data=request.data)
    if not serializer.is_valid(): return Response({"error": Error.INVALID_CREDENTIALS.value}, status.HTTP_400_BAD_REQUEST)

    validated_data = cast(dict[str, Any], serializer.validated_data)
    data = ConfigurationDTO(**validated_data)

    strategy_service.save_configuration(data.exchange, request.subject, data)
    return Response({"message": "Configuração salva com sucesso."}, status=status.HTTP_200_OK)


@api_view(["POST"])
@authenticated
def save_api(request):

    exchange = request.data["exchange"]
    serializer = BloFinApiSerializer(data=request.data)
    if not serializer.is_valid(): return Response({"error": Error.INVALID_CREDENTIALS.value}, status.HTTP_400_BAD_REQUEST)

    validated_data = cast(dict[str, Any], serializer.validated_data)
    data = ApiDTO(**validated_data)

    strategy_service.save_api(data.exchange, request.subject, data)
    return Response({"message": "API salva com sucesso."})
