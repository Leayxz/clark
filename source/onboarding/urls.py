from django.urls import path

from . import views

urlpatterns = [
    path("", views.onboarding, name="onboarding"),
    path("api/socialproof/", views.social_proof, name="social_proof"),
]
