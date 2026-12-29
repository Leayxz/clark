import json
from typing import cast

from source.container import payment_service
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .serializers import CouponSerializer, PaymentSerializer
from ..authentication.decorators import authenticated
from ..dtos import PaymentDTO, DeflowWebhookDTO
from ..errors import Error, ERROR_CODE_MAPPING


@api_view(["POST"])
@authenticated
def validate_coupon(request):

    serializer = CouponSerializer(data=request.data)
    if not serializer.is_valid(): return Response({"error": Error.INVALID_COUPON.value}, status.HTTP_400_BAD_REQUEST)

    coupon_code = cast(dict[str, str], serializer.validated_data)["coupon_code"]
    validated = payment_service.validate_coupon(coupon_code)
    if not validated: return Response(status=status.HTTP_404_NOT_FOUND)

    return Response({"coupon_code": coupon_code}, status=status.HTTP_200_OK)


@api_view(["POST"])
@authenticated
def generate_qrcode_in_pix(request):

    serializer = PaymentSerializer(data=request.data)
    if not serializer.is_valid(): return Response({"error": Error.INVALID_INPUT.value}, status.HTTP_400_BAD_REQUEST)

    payment = PaymentDTO(**cast(dict[str, str], serializer.validated_data))
    generated = payment_service.generate_payment_invoice_pix(request.subject, payment)

    if isinstance(generated, Error):
        return Response({"error": generated.value}, status=ERROR_CODE_MAPPING[generated])

    return Response({
        "payment_id": generated.payment_id,
        "qr_code": generated.qr_code,
        "coupon": generated.coupon},
        status=status.HTTP_200_OK
    )


@api_view(["POST"])
def deflow_webhook(request):

    raw_body = request.body
    signature_header = request.headers.get("DF-Signature", "")
    event_id = request.headers.get("DF-Event-Id", "")

    if not payment_service.verify_webhook_signature(raw_body, signature_header):
        return Response({"error": "Invalid Signature."}, status=status.HTTP_401_UNAUTHORIZED)

    raw_data = json.loads(raw_body)
    webhook = DeflowWebhookDTO(event=raw_data["event"], deposit_id=raw_data["data"]["id"], status=raw_data["data"]["status"])

    payment_service.process_deflow_event(webhook, event_id)
    return Response(status=status.HTTP_200_OK)


@api_view(["GET"])
@authenticated
def polling_payment_status(request):
    has_payment = payment_service.polling_has_active_payment(request.subject)
    return Response(status=status.HTTP_200_OK if has_payment else status.HTTP_404_NOT_FOUND)
