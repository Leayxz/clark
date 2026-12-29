from rest_framework import serializers


class AffiliateRegisterSerializer(serializers.Serializer):
    liquid_address = serializers.CharField(min_length=100, max_length=100, required=True)
    coupon = serializers.CharField(min_length=5, max_length=15, required=True)
    promotion_description = serializers.CharField(min_length=100, max_length=300, required=True)
