from django.urls import path
from . import api, views

urlpatterns = [
    path("strategy/", views.page_strategy, name="page_strategy"),
    path("api/v1/strategy/dashboard", api.strategy_dashboard, name="strategy_dashboard"),
    path("api/v1/strategy/enable", api.enable_automation, name="enable_automation"),
    path("api/v1/strategy/disable", api.disable_automation, name="disable_automation"),
    path("api/v1/strategy/configuration", api.save_configuration, name="save_configuration"),
    path("api/v1/strategy/api", api.save_api, name="save_api"),
]
