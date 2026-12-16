import redis, json
from datetime import timedelta
from decimal import Decimal
from typing import cast

from django.utils import timezone

from .interfaces import StrategyProtocol
from ..authentication.models import User
from ..constants import CacheKeys, Exchange
from ..dtos import ConfigurationDTO, ApiDTO


class StrategyRepository(StrategyProtocol):
    _TRIAL_DURATION_IN_DAYS = 7

    def __init__(self, client: redis.Redis):
        self._client = client


    def add_activated_automation(self, user_id: str) -> None:
        payload = {"exchange": Exchange.BLOFIN, "user_id": user_id}
        self._client.sadd(f"{CacheKeys.ALL_ACTIVATED_AUTOMATION}", json.dumps(payload))


    def get_configuration(self, user_id: str) -> ConfigurationDTO:
        raw = cast(dict[str, str], self._client.hgetall(f"{CacheKeys.AUTOMATION_CONFIGURATION}:{Exchange.BLOFIN}:{user_id}"))
        if raw: return self._build_configuration(raw)
        return self._build_default_configuration(user_id)


    def _build_default_configuration(self, user_id: str) -> ConfigurationDTO:
        configuration = ConfigurationDTO()
        self.save_configuration(user_id, configuration)
        return configuration


    def _build_configuration(self, raw: dict[str, str]) -> ConfigurationDTO:
        return ConfigurationDTO(
            margin_usd=int(raw["margin_usd"]),
            leverage=int(raw["leverage"]),
            percentage_profit=Decimal(raw.get("percentage_profit") or "0.1"),
            buy_variation=Decimal(raw.get("buy_variation") or "300"),
            last_buy_up=Decimal(raw.get("last_buy_up") or "0"),
            last_buy_down=Decimal(raw.get("last_buy_down") or "0"),
        )


    def get_status_automation(self, user_id: str) -> bool:
        payload = {"exchange": Exchange.BLOFIN, "user_id": user_id}
        automation = self._client.sismember(f"{CacheKeys.ALL_ACTIVATED_AUTOMATION}", json.dumps(payload))
        return True if automation else False


    def get_api(self, user_id: str) -> ApiDTO:
        credentials = cast(dict[str, str], self._client.hgetall(f"{CacheKeys.AUTOMATION_CREDENTIALS}:{Exchange.BLOFIN}:{user_id}"))
        if not credentials: return ApiDTO()

        return ApiDTO(API_KEY=credentials.get("API_KEY"),
                      API_SECRET=credentials.get("API_SECRET"),
                      API_PASSPHRASE=credentials.get("API_PASSPHRASE"),
                      exchange=credentials.get("EXCHANGE") or Exchange.BLOFIN)


    def save_api(self, user_id, api_data: ApiDTO) -> None:

        key = f"{CacheKeys.AUTOMATION_CREDENTIALS}:{Exchange.BLOFIN}:{user_id}"

        self._client.hset(key, mapping={
            "API_KEY": api_data.API_KEY or "",
            "API_SECRET": api_data.API_SECRET or "",
            "API_PASSPHRASE": api_data.API_PASSPHRASE or "",
        })

        self._client.expire(key, CacheKeys.THIRTY_DAYS_IN_SECONDS)


    def save_configuration(self, user_id: str, configuration: ConfigurationDTO) -> None:

        key = f"{CacheKeys.AUTOMATION_CONFIGURATION}:{Exchange.BLOFIN}:{user_id}"

        self._client.hset(key, mapping={
            "margin_usd": str(configuration.margin_usd),
            "leverage": str(configuration.leverage),
            "percentage_profit": str(configuration.percentage_profit),
            "buy_variation": str(configuration.buy_variation),
        })

        self._client.expire(key, CacheKeys.THIRTY_DAYS_IN_SECONDS)


    def remove_activated_automation(self, user_id: str) -> None:
        payload = {"exchange": Exchange.BLOFIN, "user_id": user_id}
        self._client.srem(f"{CacheKeys.ALL_ACTIVATED_AUTOMATION}", json.dumps(payload))


    def publish_event(self, channel, payload) -> None:
        self._client.publish(channel, json.dumps(payload))


    def start_trial_for_user(self, user_id: str):
        now = timezone.now()
        started = (User.objects.filter(id=user_id, trial_started_at__isnull=True).update(trial_started_at=now, trial_ends_at=now + timedelta(days=self._TRIAL_DURATION_IN_DAYS)))
        return True if started else False
