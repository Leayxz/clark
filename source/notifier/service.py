from uuid import UUID

from .repository import NotifierRepository
from ..dtos import NotifierDTO

class NotifierService:

    def __init__(self, repository: NotifierRepository) -> None:
        self._repository = repository


    def get_notifier(self, user_id: UUID) -> NotifierDTO:
        return self._repository.get_notifier(user_id)


    def save_notifier(self, user_id: UUID, notifier: NotifierDTO):
        return self._repository.save_notifier(user_id, notifier)
