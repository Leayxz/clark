import uuid
from decimal import Decimal

from django.db import models

from ..constants import PaymentStatus


class Invoice(models.Model):
    user_id = models.CharField(max_length=36, db_column="user_id")
    deposit_id = models.CharField(max_length=30, unique=True, db_index=True)
    payment_request = models.TextField()
    payment_status = models.CharField(max_length=20, default=PaymentStatus.PENDING, db_index=True)
    coupon_code = models.CharField(max_length=15, null=True, blank=True)
    affiliate_commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0"))
    affiliate_commission_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0"))
    amount_brl = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0"))
    is_founder = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    class Meta:
        db_table = "invoices"


class WebhookEvent(models.Model):
    event_id = models.CharField(max_length=100, unique=True, db_index=True)
    deposit_id = models.CharField(max_length=30)
    event_type = models.CharField(max_length=50)
    processed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "webhook_events"
