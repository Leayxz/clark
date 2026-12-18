import json, traceback
import redis.asyncio as async_redis

from collections.abc import AsyncIterator
from datetime import datetime, timezone
from decimal import Decimal
from typing import cast
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from ..constants import CacheKeys, PaymentStatus, Automation, DashboardOverview
from ..dtos import ClosedOrderDTO, OpenOrderDTO, ConfigurationDTO, CredentialsDTO
from ..events import AutomationEvent, Channel
from ..telemetry.logging import logger
from .models import ClosedOrder, Invoice, User
from .interfaces import ExchangeClient


class WSRepository:

    def __init__(self, cache_client: async_redis.Redis, database_client: async_sessionmaker[AsyncSession], exchange: str) -> None:
        self._cache_client = cache_client
        self._database_client = database_client
        self._exchange = exchange
        self._all_activated_automations: list[UUID] = []
        self._trial_ends_at: dict[UUID, datetime | None] = {}

    async def add_activated_automation(self, user_id: UUID) -> None:

        self._all_activated_automations.append(user_id)
        key = f"{Automation.ALL_ACTIVATED_AUTOMATIONS}:{self._exchange}"
        await self._cache_client.sadd(key, str(user_id))
        await self._cache_client.expire(key, CacheKeys.THIRTY_DAYS_IN_SECONDS)

    async def get_activated_automations(self) -> list[UUID]:

        raw = await self._cache_client.smembers(f"{Automation.ALL_ACTIVATED_AUTOMATIONS}:{self._exchange}")
        activated_automations = [UUID(str(user_id)) for user_id in raw]
        self._all_activated_automations = activated_automations
        print(f"🤖 AUTOMAÇOES ENCONTRADAS: {activated_automations}")
        return activated_automations

    async def save_activated_automations(self, user_ids: list[UUID]) -> None:

        self._all_activated_automations = [uid for uid in user_ids if uid not in self._all_activated_automations]

        key = f"{Automation.ALL_ACTIVATED_AUTOMATIONS}:{self._exchange}"
        pipeline = self._cache_client.pipeline()
        for user_id in user_ids:
            pipeline.sadd(key, str(user_id))
        await pipeline.execute()
        await self._cache_client.expire(key, CacheKeys.THIRTY_DAYS_IN_SECONDS)

    async def subscribe_channel(self, channel: str) -> AsyncIterator[dict]:
        
        pubsub = self._cache_client.pubsub()
        await pubsub.subscribe(channel)
        async for message in pubsub.listen():
            if message["type"] == "message":
                yield json.loads(message["data"])

    def remove_activated_automation(self, user_id: UUID) -> None:
        
        self._all_activated_automations = [uid for uid in self._all_activated_automations if uid != user_id]
        self._trial_ends_at.pop(user_id, None)

    async def deactivate_user_automation(self, user_id: UUID, exchange: str) -> None:
        
        self.remove_activated_automation(user_id)
        await self._cache_client.srem(f"{Automation.ALL_ACTIVATED_AUTOMATIONS}:{exchange}", str(user_id))
        payload = {"type": AutomationEvent.STOPPED, "user_id": str(user_id), "exchange": exchange}
        await self._cache_client.publish(Channel.AUTOMATION, json.dumps(payload))


class AutomationRepository:

    def __init__(self, cache_client: async_redis.Redis, database_client: async_sessionmaker[AsyncSession], client: ExchangeClient) -> None:
        self._cache_client = cache_client
        self._database_client = database_client
        self._client = client

        self._configurations: dict[UUID, ConfigurationDTO] = {}
        self._credentials: dict[UUID, CredentialsDTO] = {}
        self._cached_open_positions: dict[UUID, list[OpenOrderDTO]] = {}
        self._total_balance_available: dict[UUID, int] = {}

    async def get_paid_or_processed_invoice(self, user_id: UUID) -> datetime | None:

        now = datetime.now(timezone.utc)

        async with self._database_client() as session:
            result = await session.execute(
                select(Invoice.expires_at)
                .where(
                    Invoice.user_id == user_id.hex,
                    Invoice.payment_status.in_((PaymentStatus.PAID, PaymentStatus.PROCESSED)),
                    Invoice.expires_at > now)
                .limit(1)
            )

        return result.scalar_one_or_none()

    async def get_trial_ends_at(self, user_id: UUID) -> datetime | None:

        async with self._database_client() as session:
            result = await session.execute(select(User.trial_ends_at).where(User.id == user_id.hex))
            trial_ends_at = result.scalar_one_or_none()

        return trial_ends_at

    async def get_open_orders(self, user_id: UUID, credentials: CredentialsDTO, current_price: Decimal) -> list[OpenOrderDTO]:

        positions = self._cached_open_positions.get(user_id)
        if positions is not None: return positions
        positions = await self._client.get_open_orders(credentials)
        self._cached_open_positions[user_id] = positions
        self.update_up_and_down_references(user_id, current_price)
        await self.save_total_margin_exposed(user_id, positions)
        await self.save_count_of_open_orders(user_id, positions)

        print(f"🔍 Automação buscada na exchange | Usuário: {user_id} | Quantidade: {len(positions)}")
        return positions

    async def get_requirements(self, user_id: UUID) -> tuple[CredentialsDTO, ConfigurationDTO]:

        credentials = self._credentials.get(user_id)
        configuration = self._configurations.get(user_id)

        if credentials is None or configuration is None:
            raw = cast(dict[str, str], await self._cache_client.hgetall(f"{CacheKeys.AUTOMATION_CREDENTIALS}:{user_id}"))
            credentials = CredentialsDTO(**raw)
            self._credentials[user_id] = credentials
            print(f"🔑 CREDENCIAIS BUSCADAS COM SUCESSO")

            exchange = credentials.exchange
            raw = cast(dict[str, str], await self._cache_client.hgetall(f"{CacheKeys.AUTOMATION_CONFIGURATION}:{exchange}:{user_id}"))
            configuration = self._build_configuration_from_raw(raw)
            self._configurations[user_id] = configuration
            print(f"⚙️ CONFIGURACAO BUSCADAS COM SUCESSO")

        return credentials, configuration

    async def get_balance_available(self, user_id: UUID, credentials: CredentialsDTO) -> int:

        balance_available = self._total_balance_available.get(user_id)
        if balance_available is not None: return balance_available
        balance_available, balance_exposed = await self._client.get_balance_available(credentials)
        await self.save_total_balance(user_id, balance_available, balance_exposed)
        await self.save_total_balance_available(user_id, balance_available)
        return balance_available

    async def get_closed_orders_today(self, user_id: UUID) -> int:

        today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

        async with self._database_client.begin() as session:
            result = await session.execute(
                select(func.count(ClosedOrder.order_id))
                .where(ClosedOrder.user_id == str(user_id))
                .where(ClosedOrder.closed_at >= today_start)
            )

        return result.scalar() or 0

    async def save_total_margin_exposed(self, user_id: UUID, positions: list[OpenOrderDTO]) -> None:

        balance_exposed = sum((position.balance_exposed for position in positions), 0)
        key = f"{DashboardOverview.KEY_DASHBOARD_OVERVIEW}:{user_id}"

        await self._cache_client.hset(
            key,
            DashboardOverview.TOTAL_MARGIN_EXPOSE,
            str(balance_exposed),
        )

        await self._cache_client.expire(key, 1800)

    async def save_count_of_open_orders(self, user_id: UUID, positions: list[OpenOrderDTO]) -> None:

        key = f"{DashboardOverview.KEY_DASHBOARD_OVERVIEW}:{user_id}"

        await self._cache_client.hset(
            key,
            DashboardOverview.COUNT_OPEN_ORDERS,
            str(len(positions)),
        )

        await self._cache_client.expire(key, 1800)

    async def save_closed_order(self, closed_order: ClosedOrderDTO) -> None:

        try:
            async with self._database_client.begin() as session:
                session.add(ClosedOrder(
                    user_id=str(closed_order.user_id),
                    order_id=closed_order.order_id,
                    profit=int(closed_order.profit * Decimal(10**8)),
                    total_fees=int(closed_order.fees * Decimal(10**8)),
                    closed_at=closed_order.closed_at,
                ))

            logger.info("💾 Ordem Fechada Com Sucesso!",
                extra={
                    "user_id": closed_order.user_id,
                    "position_id": closed_order.order_id,
                    "profit_btc": str(closed_order.profit),
                    "fees_btc": str(closed_order.fees)
                },
            )

        except Exception as error:
            trace = traceback.extract_tb(error.__traceback__)[-1]
            print(f"❌ ERRO AO SALVAR FECHAMENTO DE ORDEM! | {type(error).__name__}: {error} | Arquivo: {trace.filename}:{trace.lineno}:1")

            logger.error(f"❌ ERRO AO SALVAR FECHAMENTO DE ORDEM!",
                extra={
                    "error": f"{type(error).__name__}: {error} | Arquivo: {trace.filename}:{trace.lineno}:1",
                },
            )

    async def save_total_balance(self, user_id: UUID, total_balance: int, balance_exposed: int) -> None:

        key = f"{DashboardOverview.KEY_DASHBOARD_OVERVIEW}:{user_id}"

        await self._cache_client.hset(
            key,
            DashboardOverview.TOTAL_BALANCE,
            str(total_balance + balance_exposed),
        )

        await self._cache_client.expire(key, 1800)

    async def save_total_balance_available(self, user_id: UUID, balance_available: int) -> None:

        self._total_balance_available[user_id] = balance_available
        key = f"{DashboardOverview.KEY_DASHBOARD_OVERVIEW}:{user_id}"

        await self._cache_client.hset(
            key,
            DashboardOverview.TOTAL_BALANCE_AVAILABLE,
            str(balance_available),
        )

        await self._cache_client.expire(key, 1800)

    async def update_total_balance_available(self, user_id: UUID, balance_available: int, balance_exposed: int) -> None:

        self._total_balance_available[user_id] = balance_available + balance_exposed
        key = f"{DashboardOverview.KEY_DASHBOARD_OVERVIEW}:{user_id}"

        await self._cache_client.hset(
            key,
            DashboardOverview.TOTAL_BALANCE_AVAILABLE,
            str(balance_available + balance_exposed),
        )

        await self._cache_client.expire(key, 1800)

    def update_up_and_down_references(self, user_id: UUID, current_price: Decimal) -> None:

        positions = self._cached_open_positions.get(user_id)

        if positions:
            self._configurations[user_id].last_buy_up = Decimal(max(position.entry_price for position in positions))
            self._configurations[user_id].last_buy_down = Decimal(min(position.entry_price for position in positions))
        else:
            self._configurations[user_id].last_buy_up = Decimal(current_price)
            self._configurations[user_id].last_buy_down = Decimal(current_price)

        print(f"📊 REFERENCIAS ATUALIZADAS COM SUCESSO | UP: {self._configurations[user_id].last_buy_up} | DOWN: {self._configurations[user_id].last_buy_down}")

    def add_open_order(self, user_id: UUID, position: OpenOrderDTO) -> None:

        self._cached_open_positions[user_id].append(position)

    def remove_closed_order(self, positions: list[OpenOrderDTO], order_id: str) -> None:

        for position in positions:
            if position.order_id == order_id:
                positions.remove(position)
                return

    def clear_user_memory_state(self, user_id: UUID) -> None:

        self._configurations.pop(user_id, None)
        self._credentials.pop(user_id, None)
        self._cached_open_positions.pop(user_id, None)
        self._total_balance_available.pop(user_id, None)

    def _build_configuration_from_raw(self, raw: dict[str, str]) -> ConfigurationDTO:

        return ConfigurationDTO(
            margin_usd=int(raw["margin_usd"]),
            leverage=int(raw["leverage"]),
            percentage_profit=Decimal(raw.get("percentage_profit") or "0.1"),
            buy_variation=int(raw.get("buy_variation") or "300"),
            last_buy_up=Decimal(raw.get("last_buy_up") or "0"),
            last_buy_down=Decimal(raw.get("last_buy_down") or "0"),
        )
