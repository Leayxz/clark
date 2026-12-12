from decimal import Decimal
from rest_framework import serializers


class BloFinSerializer(serializers.Serializer):
    margin_usd = serializers.IntegerField(min_value=1, required=True)
    leverage = serializers.IntegerField(min_value=1, max_value=5, required=True)
    buy_variation = serializers.DecimalField(max_digits=5, decimal_places=0, min_value=300, required=True)
    percentage_profit = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=Decimal("0.1"), required=True)


class BloFinApiSerializer(serializers.Serializer):
    API_KEY = serializers.CharField(max_length=32, required=True, allow_blank=False)
    API_SECRET = serializers.CharField(max_length=32, required=True, allow_blank=False)
    API_PASSPHRASE = serializers.CharField(required=False, allow_blank=True)
