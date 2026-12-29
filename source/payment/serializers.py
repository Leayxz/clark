from rest_framework import serializers


class CouponSerializer(serializers.Serializer):
    coupon_code = serializers.CharField(min_length=5, max_length=10, allow_blank=False)


class PaymentSerializer(serializers.Serializer):
    coupon_code = serializers.CharField(min_length=5, max_length=10, allow_blank=True, allow_null=True, required=False, default="")
    payer_tax_number = serializers.CharField(min_length=11, max_length=14, allow_blank=False, required=True)
