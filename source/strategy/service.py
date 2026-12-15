from .interfaces import StrategyProtocol
from ..dtos import ConfigurationDTO, ApiDTO
from ..events import AutomationEvent, Channel
from ..constants import Exchange


class StrategyService:

    def __init__(self, repository: StrategyProtocol) -> None:
        self._repository = repository


    def get_automation_overview(self, user_id: str) -> tuple[ConfigurationDTO, ApiDTO, bool]:
        configuration = self._repository.get_configuration(user_id)
        api = self._repository.get_api(user_id)
        automation_status = self._repository.get_status_automation(user_id)
        return configuration, api, automation_status


    def enable_automation(self, user_id: str) -> bool:

        if not self._repository.ensure_user_has_automation_access(user_id):
            return False

        self._repository.add_activated_automation(user_id)
        payload = {"type": AutomationEvent.STARTED, "user_id": user_id, "exchange": Exchange.BLOFIN}
        self._repository.publish_event(Channel.AUTOMATION, payload)
        return True


    def disable_automation(self, user_id: str) -> None:
        self._repository.remove_activated_automation(user_id)
        payload = {"type": AutomationEvent.STOPPED, "user_id": user_id, "exchange": Exchange.BLOFIN}
        self._repository.publish_event(Channel.AUTOMATION, payload)


    def save_api(self, user_id: str, api: ApiDTO):
        self._repository.save_api(user_id, api)


    def save_configuration(self, user_id: str, configuration: ConfigurationDTO):
        self._repository.save_configuration(user_id, configuration)
