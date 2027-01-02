import redis

from django.utils import timezone
from datetime import datetime, timedelta

from source.affiliate.models import Affiliate

from ..authentication.models import User
from ..constants import AffiliateTier, Automation, PaymentStatus
from ..dtos import DeflowExchangeDTO
from .models import Invoice, WebhookEvent


class PaymentRepository:

    def __init__(self, cache_client: redis.Redis) -> None:
        self._cache_client = cache_client
        self.FOUNDER_INACTIVITY_DAYS = 60


    def validate_coupon(self, coupon_code: str) -> bool:
        return Affiliate.objects.filter(coupon_code=coupon_code).exists()


    def get_total_active_users_with_coupon(self, coupon_code: str):
        return Invoice.objects.filter(payment_status=PaymentStatus.PAID, coupon_code=coupon_code).count()


    def get_commission_rate(self, coupon_code: str) -> int:

        paying_users = (
            Invoice.objects
            .filter(coupon_code=coupon_code, payment_status__in=[PaymentStatus.PAID, PaymentStatus.PROCESSED])
            .exclude(payment_status=PaymentStatus.REFUNDED).count()
        )

        if paying_users >= AffiliateTier.OURO:
            return AffiliateTier.OURO

        elif paying_users >= AffiliateTier.PRATA:
            return AffiliateTier.PRATA

        return AffiliateTier.BRONZE


    def save_invoice(self, user_id: str, invoice: DeflowExchangeDTO) -> None:

        expires_at = datetime.now(timezone.utc) + timedelta(days=30)

        Invoice.objects.create(
            user_id=user_id,
            deposit_id=invoice.payment_id,
            payment_request=invoice.qr_code,
            amount_brl=invoice.amount_brl,
            payment_status=invoice.status,
            coupon_code=invoice.coupon,
            affiliate_commission_rate=invoice.affiliate_commission_rate,
            affiliate_commission_amount=invoice.affiliate_commission_amount,
            expires_at=expires_at,
        )


    def get_paid_or_processed_invoice(self, user_id: str) -> bool:

        paid_or_processed = (
            Invoice.objects
            .filter(
                user_id=user_id,
                payment_status__in=(PaymentStatus.PAID, PaymentStatus.PROCESSED),
                expires_at__gt=timezone.now())
            .first())

        return True if paid_or_processed else False


    def get_invoice_by_id(self, deposit_id: str) -> Invoice | None:
        return Invoice.objects.filter(deposit_id=deposit_id).first()


    def update_invoice_status(self, deposit_id: str, status: str) -> None:
        Invoice.objects.filter(deposit_id=deposit_id).update(payment_status=status)


    def has_active_trial(self, user_id: str) -> bool:
        trial_ends_at = (User.objects.filter(id=user_id).values_list("trial_ends_at", flat=True).first())
        return True if trial_ends_at is not None and trial_ends_at > timezone.now() else False


    def get_webhook_event(self, event_id: str) -> WebhookEvent | None:
        return WebhookEvent.objects.filter(event_id=event_id).first()


    def save_webhook_event(self, event_id: str, deposit_id: str, event_type: str) -> None:
        WebhookEvent.objects.create(event_id=event_id, deposit_id=deposit_id, event_type=event_type)


    def count_active_founders(self) -> int:
        return (
            User.objects
            .filter(founder=True, founder_expires_at__gt=timezone.now())
            .count()
        )


    def count_expired_founders(self) -> int:
        return (
            User.objects
            .filter(founder=True, founder_expires_at__lte=timezone.now())
            .count()
        )


    def set_user_new_founder(self, user_id: str) -> None:
        expires_at = timezone.now() + timedelta(days=self.FOUNDER_INACTIVITY_DAYS)
        User.objects.filter(id=user_id).update(founder=True, founder_expires_at=expires_at)


    def get_user_by_id(self, user_id: str) -> User | None:
        return User.objects.filter(id=user_id).first()
