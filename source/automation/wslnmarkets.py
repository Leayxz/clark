import asyncio, traceback
from decimal import Decimal
from uuid import UUID
from datetime import datetime, timezone

from ..constants import Exchange
from ..events import AutomationEvent, Channel
from ..telemetry.logging import logger
from .container import automation_repository, lnmarkets_service, lnmarkets_client, ws_lnm_repository
from .repository import AutomationRepository, WSUserStateRepository
from .service import AutomationService
from .apps import Telemetry
from .providers.lnmarkets import LNMClient


class WSLNM:

    def __init__(
            self,
            repository: AutomationRepository,
            client: LNMClient,
            lnmarkets_service: AutomationService,
            ws_lnm_repository: WSUserStateRepository) -> None:

            self._repository = repository
            self._client = client
            self._lnmarkets_service = lnmarkets_service
            self._ws_lnm_repository = ws_lnm_repository

            self._users_with_running_automation: set[UUID] = set()
            self._pending_automation_tasks: set[asyncio.Task] = set()
            self._paid_or_processed_invoices: dict[UUID, datetime | None] = {}
            self._trial_ends_at: dict[UUID, datetime | None] = {}


    async def start_automation(self) -> None:

        await self._recover_all_active_automations()
        await asyncio.gather(self.listen_price_tick(), self.listen_enable_disable_automations())


    async def listen_price_tick(self) -> None:

        print("🚀 Automação LN Markets perp ativada")

        async for current_price in self._client.listen_ticket():
            for user_id in await self._ws_lnm_repository.get_activated_automations():

                if user_id in self._users_with_running_automation:
                    continue

                self._users_with_running_automation.add(user_id)
                task = asyncio.create_task(self.process_user_automation(user_id, current_price))
                self._pending_automation_tasks.add(task)
                task.add_done_callback(self._pending_automation_tasks.discard)


    async def process_user_automation(self, user_id: UUID, current_price: Decimal) -> None:

        try:
            if await self._ensure_user_has_automation_access(user_id):
                return await self._lnmarkets_service.execute_automation(user_id, current_price)

            return await self._clear_state_for_access_denied(user_id)

        except Exception as error:
            trace = traceback.extract_tb(error.__traceback__)[-1]
            print(f"❌ {type(error).__name__}: {error} | Arquivo: {trace.filename}:{trace.lineno}:1")

        finally:
            await self._cleanup_user_automation(user_id)


    async def _clear_state_for_access_denied(self, user_id: UUID) -> None:

        print(f"🧹 Limpando estado de memória | Usuário: {user_id}")
        logger.info("Limpando estado de memória | Usuário: %s", user_id)
        self._repository.clear_user_memory_state(user_id)

        print(f"🧹 Desativando automação na exchange | Usuário: {user_id}")
        logger.info("Desativando automação na exchange | Usuário: %s", user_id)
        await self._ws_lnm_repository.deactivate_user_automation(user_id, Exchange.LNMARKETS)


    async def _cleanup_user_automation(self, user_id: UUID) -> None:

        self._users_with_running_automation.discard(user_id)


    async def listen_enable_disable_automations(self) -> None:

        async for payload in self._ws_lnm_repository.subscribe_channel(Channel.AUTOMATION):

            if payload.get("exchange") != Exchange.LNMARKETS:
                continue

            user_id = UUID(payload.get("user_id"))

            if payload["type"] == AutomationEvent.STARTED:
                print(f"🟢 Automação ligada | Usuário: {user_id}")
                logger.info("Automação ligada | Usuário: %s", user_id)
                await self._ws_lnm_repository.add_activated_automation(user_id)

            elif payload["type"] == AutomationEvent.STOPPED:
                print(f"🔴 Automação desligada | Usuário: {user_id}")
                logger.info("Automação desligada | Usuário: %s", user_id)

                print(f"🧹 Limpando estado de memória | Usuário: {user_id}")
                logger.info("Limpando estado de memória | Usuário: %s", user_id)
                self._repository.clear_user_memory_state(user_id)

                print(f"🧹 Removendo automação ativada | Usuário: {user_id}")
                logger.info("Removendo automação ativada | Usuário: %s", user_id)
                self._ws_lnm_repository.remove_activated_automation(user_id)

                print(f"🧹 Removendo automação em execução | Usuário: {user_id}")
                logger.info("Removendo automação em execução | Usuário: %s", user_id)
                self._users_with_running_automation.discard(user_id)

    async def _ensure_user_has_automation_access(self, user_id: UUID) -> bool:

        paid_or_processed = self._paid_or_processed_invoices.get(user_id)
        trial_ends_at = self._trial_ends_at.get(user_id)

        if not paid_or_processed:
            paid_or_processed = await self._repository.get_paid_or_processed_invoice(user_id)
            self._paid_or_processed_invoices[user_id] = paid_or_processed
            if paid_or_processed and paid_or_processed > datetime.now(timezone.utc): return True

        if not trial_ends_at:
            trial_ends_at = await self._repository.get_trial_ends_at(user_id)
            self._trial_ends_at[user_id] = trial_ends_at
            if trial_ends_at and trial_ends_at > datetime.now(timezone.utc): return True

        return False

    async def _recover_all_active_automations(self) -> None:

        activated = await self._ws_lnm_repository.get_activated_automations()
        await self._ws_lnm_repository.save_activated_automations(activated)


try:
    Telemetry.initialize()
    executor = WSLNM(automation_repository, lnmarkets_client, lnmarkets_service, ws_lnm_repository)
    asyncio.run(executor.start_automation())

except Exception as error:
    trace = traceback.extract_tb(error.__traceback__)[-1]
    print(f"❌ {type(error).__name__}: {error} | Arquivo: {trace.filename}:{trace.lineno}:1")
