import asyncio, traceback
from uuid import UUID

from ..constants import Exchanges as EXCHANGES
from ..events import AutomationEvent, Channel
from .container import automation_executor_repository, hyperliquid_repository, hyperliquid_service, ws_repository
from .providers.hyperliquid import HyperliquidClient
from .repository import AutomationExecutorRepository, WSUserStateRepository
from .service import HPLService


async def websocket_hyperliquid(hyperliquid_service: HPLService, repository: WSUserStateRepository):

    await repository.synchronize_websocket(EXCHANGES.HYPERLIQUID)

    async for current_price in HyperliquidClient().subscribe_ticker():
        for user_id in repository.get_all_activated_automations():
            await hyperliquid_service.execute_automation(user_id, current_price)


async def listen_enable_disable_automations(ws_repository: WSUserStateRepository,
                                            automation_executor_repository: AutomationExecutorRepository):

    async for payload in ws_repository.subscribe_channel(Channel.AUTOMATION):

        if payload.get("exchange") != EXCHANGES.HYPERLIQUID:
            continue

        if payload["type"] == AutomationEvent.STARTED:
            ws_repository.add_activated_automation(UUID(payload.get("user_id")), str(payload.get("exchange")))

        elif payload["type"] == AutomationEvent.STOPPED:
            hyperliquid_repository.clear_user_memory_state(UUID(payload.get('user_id')))
            ws_repository.remove_activated_automation(UUID(payload.get('user_id')))


async def main():
    await asyncio.gather(
        websocket_hyperliquid(hyperliquid_service, ws_repository),
        listen_enable_disable_automations(ws_repository, automation_executor_repository),
    )


try:
    asyncio.run(main())

except Exception as error:
    trace = traceback.extract_tb(error.__traceback__)[-1]
    print(f"❌ {type(error).__name__}: {error} | Arquivo: {trace.filename}:{trace.lineno}:1")
