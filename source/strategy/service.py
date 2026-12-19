from .interfaces import StrategyProtocol
from ..dtos import ConfigurationDTO, CredentialsDTO
from ..events import AutomationEvent, Channel
from ..payment.service import PaymentService


class StrategyService:

    def __init__(self, repository: StrategyProtocol, payment_service: PaymentService) -> None:
        self._repository = repository
        self._payment_service = payment_service

    def get_automation_overview(self, user_id: str) -> tuple[ConfigurationDTO, CredentialsDTO, bool]:
        configuration = self._repository.get_configuration(user_id)
        api = self._repository.get_api(user_id)
        automation_status = self._repository.get_status_automation(user_id)
        return configuration, api, automation_status

    def enable_automation(self, user_id: str, exchange: str) -> bool:

        if self._payment_service.ensure_user_has_automation_access(user_id):
            self._publish_started_event(user_id, exchange)
            self._repository.save_activated_automation(user_id)
            return True

        if not self._repository.save_trial_for_user(user_id): return False

        self._publish_started_event(user_id, exchange)
        self._repository.save_activated_automation(user_id)
        return True

    def disable_automation(self, user_id: str, exchange: str) -> None:
        self._repository.remove_activated_automation(user_id)
        payload = {"type": AutomationEvent.STOPPED, "user_id": user_id, "exchange": exchange}
        self._repository.publish_event(Channel.AUTOMATION, payload)

    def save_api(self, user_id: str, api: CredentialsDTO):
        self._repository.save_api(user_id, api)

    def save_configuration(self, user_id: str, configuration: ConfigurationDTO) -> None:
        self._repository.save_configuration(user_id, configuration)

    def _publish_started_event(self, user_id: str, exchange: str) -> None:
        payload = {"type": AutomationEvent.STARTED, "user_id": user_id, "exchange": exchange}
        self._repository.publish_event(Channel.AUTOMATION, payload)
