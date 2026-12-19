from decimal import Decimal
from rest_framework import serializers


class ConfigurationSerializers(serializers.Serializer):
    margin_usd = serializers.IntegerField(min_value=1, required=True)
    leverage = serializers.IntegerField(min_value=1, max_value=5, required=True)
    buy_variation = serializers.DecimalField(max_digits=5, decimal_places=0, min_value=300, required=True)
    percentage_profit = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=Decimal("0.1"), required=True)


class CredentialsSerializers(serializers.Serializer):
    api_key = serializers.CharField(max_length=44, required=True, allow_blank=False)
    secret_key = serializers.CharField(max_length=88, required=True, allow_blank=False)
    passphrase = serializers.CharField(required=False, allow_blank=True)
    exchange = serializers.CharField(required=True, allow_blank=False)
