import asyncio, traceback
from decimal import Decimal
from uuid import UUID

from ..constants import Exchange
from ..events import AutomationEvent, Channel
from ..telemetry.logging import logger
from .container import automation_repository, automation_service, blofin_client, ws_repository
from .repository import AutomationRepository, BlofinClient, WSUserStateRepository
from .service import AutomationService
from .apps import Telemetry


class WSBlofin:

    def __init__(
            self,
            repository: AutomationRepository,
            client: BlofinClient,
            automation_service: AutomationService,
            ws_repository: WSUserStateRepository) -> None:

            self._repository = repository
            self._client = client
            self._automation_service = automation_service
            self._ws_repository = ws_repository

            self._users_with_completed_setup: set[UUID] = set()
            self._users_with_running_automation: set[UUID] = set()
            self._pending_automation_tasks: set[asyncio.Task] = set()


    async def process_user_automation(self, user_id: UUID, current_price: Decimal) -> None:

        try:
            if not await self._automation_service.ensure_user_has_automation_access(user_id):
                await self._clear_state_for_access_denied(user_id)
                return

            if user_id not in self._users_with_completed_setup:
                await self._setup_user_automation(user_id)

            await self._automation_service.execute_automation(user_id, current_price)

        except Exception as error:
            trace = traceback.extract_tb(error.__traceback__)[-1]
            print(f"❌ {type(error).__name__}: {error} | Arquivo: {trace.filename}:{trace.lineno}:1")
            self._users_with_completed_setup.discard(user_id)

        finally:
            await self._cleanup_user_automation(user_id)


    async def _clear_state_for_access_denied(self, user_id: UUID) -> None:
        print(f"🧹 Limpando estado de memória | Usuário: {user_id}")
        logger.info("Limpando estado de memória | Usuário: %s", user_id)
        self._repository.clear_user_memory_state(user_id)

        print(f"🧹 Desativando automação na exchange | Usuário: {user_id}")
        logger.info("Desativando automação na exchange | Usuário: %s", user_id)
        await self._ws_repository.deactivate_user_automation(user_id, Exchange.BLOFIN)

        print(f"🧹 Removendo setup concluído | Usuário: {user_id}")
        logger.info("Removendo setup concluído | Usuário: %s", user_id)
        self._users_with_completed_setup.discard(user_id)


    async def _setup_user_automation(self, user_id: UUID) -> None:
        await self._automation_service.setup_blofin_account(user_id)
        self._users_with_completed_setup.add(user_id)


    async def _cleanup_user_automation(self, user_id: UUID) -> None:
        self._users_with_running_automation.discard(user_id)


    async def _listen_price_tick(self) -> None:

        print("🚀 Automação BloFin perp ativada")

        async for current_price in self._client.subscribe_ticker():
            for user_id in self._ws_repository.get_all_activated_automations():
                if user_id in self._users_with_running_automation:
                    continue
                self._users_with_running_automation.add(user_id)
                task = asyncio.create_task(self.process_user_automation(user_id, current_price))
                self._pending_automation_tasks.add(task)
                task.add_done_callback(self._pending_automation_tasks.discard)


    async def listen_enable_disable_automations(self) -> None:
        async for payload in self._ws_repository.subscribe_channel(Channel.AUTOMATION):

            if payload.get("exchange") != Exchange.BLOFIN:
                continue

            user_id = UUID(payload.get("user_id"))

            if payload["type"] == AutomationEvent.STARTED:
                print(f"🟢 Automação ligada | Usuário: {user_id}")
                logger.info("Automação ligada | Usuário: %s", user_id)
                self._ws_repository.add_activated_automation(user_id, str(payload.get("exchange")))
                await self._ws_repository.load_trial_ends_at(user_id)

            elif payload["type"] == AutomationEvent.STOPPED:
                print(f"🔴 Automação desligada | Usuário: {user_id}")
                logger.info("Automação desligada | Usuário: %s", user_id)

                print(f"🧹 Limpando estado de memória | Usuário: {user_id}")
                logger.info("Limpando estado de memória | Usuário: %s", user_id)
                self._repository.clear_user_memory_state(user_id)

                print(f"🧹 Removendo automação ativada | Usuário: {user_id}")
                logger.info("Removendo automação ativada | Usuário: %s", user_id)
                self._ws_repository.remove_activated_automation(user_id)

                print(f"🧹 Removendo automação em execução | Usuário: {user_id}")
                logger.info("Removendo automação em execução | Usuário: %s", user_id)
                self._users_with_running_automation.discard(user_id)

                print(f"🧹 Removendo setup concluído | Usuário: {user_id}")
                logger.info("Removendo setup concluído | Usuário: %s", user_id)
                self._users_with_completed_setup.discard(user_id)


    async def main(self) -> None:
        await self._ws_repository.synchronize_websocket(Exchange.BLOFIN)

        await asyncio.gather(
            self._listen_price_tick(),
            self.listen_enable_disable_automations(),
        )


try:
    Telemetry.initialize()
    executor = WSBlofin(automation_repository, blofin_client, automation_service, ws_repository)
    asyncio.run(executor.main())

except Exception as error:
    trace = traceback.extract_tb(error.__traceback__)[-1]
    print(f"❌ {type(error).__name__}: {error} | Arquivo: {trace.filename}:{trace.lineno}:1")
