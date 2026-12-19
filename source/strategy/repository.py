import redis, json

from datetime import timedelta, datetime, timezone
from decimal import Decimal
from typing import cast

from ..authentication.models import User
from ..constants import CacheKeys, Automation
from ..dtos import ConfigurationDTO, CredentialsDTO
from .interfaces import StrategyProtocol


class StrategyRepository(StrategyProtocol):
    _TRIAL_DURATION_IN_DAYS = 7

    def __init__(self, client: redis.Redis, exchange: str):
        self._client = client
        self.EXCHANGE = exchange

    def get_configuration(self, user_id: str) -> ConfigurationDTO:
        raw = cast(dict[str, str], self._client.hgetall(f"{CacheKeys.AUTOMATION_CONFIGURATION}:{self.EXCHANGE}:{user_id}"))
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
            buy_variation=int(raw.get("buy_variation") or "300"),
            last_buy_up=Decimal(raw.get("last_buy_up") or "0"),
            last_buy_down=Decimal(raw.get("last_buy_down") or "0"),
        )

    def get_status_automation(self, user_id: str) -> bool:

        automation = self._client.sismember(f"{Automation.ALL_ACTIVATED_AUTOMATIONS}:{self.EXCHANGE}", user_id)
        return True if automation else False

    def get_api(self, user_id: str) -> CredentialsDTO:

        credentials = cast(dict[str, str], self._client.hgetall(f"{CacheKeys.AUTOMATION_CREDENTIALS}:{user_id}"))

        if not credentials:
            return CredentialsDTO(
                api_key="",
                secret_key="",
                passphrase="",
                exchange=""
            )

        return CredentialsDTO(
            api_key=credentials.get("api_key") or "",
            secret_key=credentials.get("secret_key") or "",
            passphrase=credentials.get("passphrase") or "",
            exchange=credentials.get("exchange") or "",
        )

    def save_api(self, user_id: str, api_data: CredentialsDTO) -> None:

        key = f"{CacheKeys.AUTOMATION_CREDENTIALS}:{user_id}"

        self._client.hset(key, mapping={
            "api_key": api_data.api_key or "",
            "secret_key": api_data.secret_key or "",
            "passphrase": api_data.passphrase or "",
            "exchange": api_data.exchange or self.EXCHANGE,
        })

        self._client.expire(key, CacheKeys.THIRTY_DAYS_IN_SECONDS)

    def save_configuration(self, user_id: str, configuration: ConfigurationDTO) -> None:

        key = f"{CacheKeys.AUTOMATION_CONFIGURATION}:{self.EXCHANGE}:{user_id}"

        self._client.hset(key, mapping={
            "margin_usd": str(configuration.margin_usd),
            "leverage": str(configuration.leverage),
            "percentage_profit": str(configuration.percentage_profit / 100),
            "buy_variation": str(configuration.buy_variation),
        })

        self._client.expire(key, CacheKeys.THIRTY_DAYS_IN_SECONDS)

    def remove_activated_automation(self, user_id: str) -> None:
        self._client.srem(f"{Automation.ALL_ACTIVATED_AUTOMATIONS}:{self.EXCHANGE}", user_id)

    def save_activated_automation(self, user_id: str) -> None:
        raw_data = self._client.sadd(f"{Automation.ALL_ACTIVATED_AUTOMATIONS}:{self.EXCHANGE}", user_id)
        print(f"SALVOU COM SUCESSO: {raw_data}")

    def publish_event(self, channel, payload) -> None:
        self._client.publish(channel, json.dumps(payload))

    def start_trial_for_user(self, user_id: str):

        started = (
            User.objects
            .filter(id=user_id, trial_started_at__isnull=True)
            .update(trial_started_at=datetime.now(timezone.utc), trial_ends_at=datetime.now(timezone.utc) + timedelta(days=self._TRIAL_DURATION_IN_DAYS))    
        )

        return True if started else False
