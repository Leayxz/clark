import asyncio, traceback
from decimal import Decimal
from uuid import UUID

from ..constants import EXCHANGE
from ..events import AutomationEvent, Channel
from ..telemetry.logging import logger
from .container import automation_repository, automation_service, blofin_client, ws_repository
from .repository import WSUserStateRepository


class WSBlofin:

    def __init__(self, repository, client, service, ws_repository: WSUserStateRepository) -> None:
        self._repository = repository
        self._client = client
        self._service = service
        self._ws_repository = ws_repository

        self._users_with_running_automation: set[UUID] = set()
        self._users_with_completed_setup: set[UUID] = set()
        self._pending_automation_tasks: set[asyncio.Task] = set()


    async def process_user_automation_tick(self, user_id: UUID, current_price: Decimal) -> None:
        try:
            if not await self._ws_repository.verify_user_has_automation_access(user_id):
                self._repository.clear_user_memory_state(user_id)
                await self._ws_repository.deactivate(user_id, EXCHANGE)
                self._users_with_completed_setup.discard(user_id)
                return

            if user_id not in self._users_with_completed_setup:
                await self._service.setup_blofin_account(user_id)
                self._users_with_completed_setup.add(user_id)

            await self._service.execute_automation(user_id, current_price)
            logger.info("🚀 Automação BloFin perp ativada", extra={"user_id": user_id})

        finally:
            self._users_with_running_automation.discard(user_id)


    async def blofin_listen_ticker(self) -> None:
        async for current_price in self._client.subscribe_ticker():
            for user_id in self._ws_repository.get_all_activated_automations():
                if user_id in self._users_with_running_automation:
                    continue
                self._users_with_running_automation.add(user_id)
                task = asyncio.create_task(self.process_user_automation_tick(user_id, current_price))
                self._pending_automation_tasks.add(task)
                task.add_done_callback(self._pending_automation_tasks.discard)


    async def listen_enable_disable_automations(self) -> None:
        async for payload in self._ws_repository.subscribe_channel(Channel.AUTOMATION):

            if payload.get("exchange") != EXCHANGE:
                continue

            user_id = UUID(payload.get("user_id"))

            if payload["type"] == AutomationEvent.STARTED:
                self._ws_repository.add_activated_automation(user_id, str(payload.get("exchange")))
                await self._ws_repository.load_trial_ends_at(user_id)

            elif payload["type"] == AutomationEvent.STOPPED:
                self._repository.clear_user_memory_state(user_id)
                self._ws_repository.remove_activated_automation(user_id)
                self._users_with_running_automation.discard(user_id)
                self._users_with_completed_setup.discard(user_id)


    async def main(self) -> None:
        await self._ws_repository.synchronize_websocket(EXCHANGE)

        await asyncio.gather(
            self.blofin_listen_ticker(),
            self.listen_enable_disable_automations(),
        )


try:
    executor = WSBlofin(automation_repository, blofin_client, automation_service, ws_repository)
    asyncio.run(executor.main())

except Exception as error:
    trace = traceback.extract_tb(error.__traceback__)[-1]
    print(f"❌ {type(error).__name__}: {error} | Arquivo: {trace.filename}:{trace.lineno}:1")
