from django.urls import path
from . import api, views

urlpatterns = [
    path("payment/", views.page_payment, name="page_payment"),
    path("api/v1/coupon/validate", api.validate_coupon, name="validate_coupon"),
    path("api/v1/payment/create/pix", api.generate_qrcode_in_pix, name="generate_qrcode_in_pix"),
    path("api/v1/webhooks/deflow", api.deflow_webhook, name="deflow_webhook"),
    path("api/v1/payment/status/", api.polling_payment_status, name="polling_payment_status"),
]
