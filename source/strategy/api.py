from typing import cast, Any

from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view

from ..authentication.decorators import authenticated
from ..telemetry.logging import logger
from .serializers import ConfigurationSerializers, CredentialsSerializers
from ..container import strategy_service
from ..errors import Error
from ..dtos import ConfigurationDTO, CredentialsDTO
from ..constants import Exchange


@api_view(["GET"])
@authenticated
def strategy_dashboard(request):

    configuration, credentials, status_automation = strategy_service.get_automation_overview(request.subject)

    return Response({
        "api_key": credentials.api_key,
        "secret_key": credentials.secret_key,
        "passphrase": credentials.passphrase,
        "exchange": credentials.exchange,
        "status_automation": status_automation,
        "margin_usd": configuration.margin_usd,
        "leverage": configuration.leverage,
        "percentage_profit": configuration.percentage_profit,
        "buy_variation": configuration.buy_variation}, status.HTTP_200_OK
    )


@api_view(["POST"])
@authenticated
def enable_automation(request):

    enabled = strategy_service.enable_automation(request.subject, Exchange.LNMARKETS)
    if not enabled: return Response({"error": Error.TRIAL_EXPIRED.value}, status.HTTP_402_PAYMENT_REQUIRED)
    return Response(status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
@authenticated
def disable_automation(request):

    strategy_service.disable_automation(request.subject, Exchange.LNMARKETS)
    return Response(status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
@authenticated
def save_configuration(request):

    serializer = ConfigurationSerializers(data=request.data)

    if not serializer.is_valid():
        logger.warning("Erro de validação ao salvar configuração: %s", serializer.errors)
        return Response({"error": Error.INVALID_CREDENTIALS.value}, status.HTTP_400_BAD_REQUEST)

    validated_data = cast(dict[str, Any], serializer.validated_data)
    data = ConfigurationDTO(**validated_data)

    strategy_service.save_configuration(request.subject, data)
    return Response({"message": "Configuração salva com sucesso."}, status=status.HTTP_200_OK)


@api_view(["POST"])
@authenticated
def save_api(request):

    serializer = CredentialsSerializers(data=request.data)

    if not serializer.is_valid():
        return Response({"error": Error.INVALID_CREDENTIALS.value}, status.HTTP_400_BAD_REQUEST)

    validated_data = cast(dict[str, Any], serializer.validated_data)
    data = CredentialsDTO(**validated_data)

    strategy_service.save_api(request.subject, data)
    return Response({"message": "API salva com sucesso."})
