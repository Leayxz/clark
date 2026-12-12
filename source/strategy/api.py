from typing import cast, Any

from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view

from ..authentication.decorators import authenticated
from ..telemetry.logging import logger
from .serializers import BloFinSerializer, BloFinApiSerializer
from ..container import strategy_service
from ..errors import Error
from ..dtos import ConfigurationDTO, ApiDTO
from ..constants import Exchange


@api_view(["GET"])
@authenticated
def strategy_dashboard(request):

    configuration, credentials, status_automation = strategy_service.get_automation_overview(Exchange.BLOFIN, request.subject)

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
    enabled = strategy_service.enable_automation(Exchange.BLOFIN, request.subject)
    if not enabled: return Response({"error": Error.TRIAL_EXPIRED.value}, status.HTTP_402_PAYMENT_REQUIRED)
    return Response(status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
@authenticated
def disable_automation(request):
    strategy_service.disable_automation(Exchange.BLOFIN, request.subject)
    return Response(status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
@authenticated
def save_configuration(request):
    
    serializer = BloFinSerializer(data=request.data)
    
    if not serializer.is_valid():
        logger.warning("Erro de validação ao salvar configuração: %s", serializer.errors)
        return Response({"error": Error.INVALID_CREDENTIALS.value}, status.HTTP_400_BAD_REQUEST)

    validated_data = cast(dict[str, Any], serializer.validated_data)
    data = ConfigurationDTO(**validated_data)
    
    strategy_service.save_configuration(Exchange.BLOFIN, request.subject, data)
    return Response({"message": "Configuração salva com sucesso."}, status=status.HTTP_200_OK)


@api_view(["POST"])
@authenticated
def save_api(request):

    serializer = BloFinApiSerializer(data=request.data)

    if not serializer.is_valid():
        logger.warning("Erro de validação ao salvar API: %s", serializer.errors)
        return Response({"error": Error.INVALID_CREDENTIALS.value}, status.HTTP_400_BAD_REQUEST)

    validated_data = cast(dict[str, Any], serializer.validated_data)
    data = ApiDTO(**validated_data)

    strategy_service.save_api(Exchange.BLOFIN, request.subject, data)
    return Response({"message": "API salva com sucesso."})
