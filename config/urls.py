from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include("source.authentication.urls")),
    path('', include("source.dashboard.urls")),
    path('', include("source.strategy.urls")),
    path('', include("source.notifier.urls")),
    path('', include("source.payment.urls")),
    path('', include("source.onboarding.urls")),
    path('', include("source.operations.urls")),
    path('', include("source.affiliate.urls")),
]
