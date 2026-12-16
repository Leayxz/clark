import json, traceback
import redis.asyncio as async_redis

from collections.abc import AsyncIterator
from datetime import datetime, timezone
from decimal import Decimal
from typing import cast
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from ..constants import CacheKeys, PaymentStatus, Exchange, DashboardOverview
from ..dtos import ClosedOrderDTO, OpenOrderDTO, ConfigurationDTO, CredentialsDTO
from ..events import AutomationEvent, Channel
from ..telemetry.logging import logger
from .models import ClosedOrder, Invoice, User
from .providers.blofin import BlofinClient


class WSUserStateRepository:

    def __init__(self, cache_client: async_redis.Redis, database_client: async_sessionmaker[AsyncSession]) -> None:
        self._cache_client = cache_client
        self._database_client = database_client
        self._all_activated_automations: list[UUID] = []
        self._trial_ends_at: dict[UUID, datetime | None] = {}


    def add_activated_automation(self, user_id: UUID, exchange: str) -> None:
        self._all_activated_automations.append(user_id)


    def get_all_activated_automations(self) -> list[UUID]:
        return self._all_activated_automations


    async def verify_user_has_automation_access(self, user_id: UUID) -> bool:

        now = datetime.now(timezone.utc)

        async with self._database_client() as session:

            paid = await session.execute(
                select(Invoice.user_id)
                .where(
                    Invoice.user_id == user_id.hex,
                    Invoice.payment_status.in_((PaymentStatus.PAID, PaymentStatus.PROCESSED)),
                    Invoice.expires_at > now)
                .limit(1)
            )

            if paid.first() is not None:
                return True

            trial_ends_at = self._trial_ends_at.get(user_id)

            if trial_ends_at is None:
                result = await session.execute(select(User.trial_ends_at).where(User.id == user_id.hex))
                trial_ends_at = self._normalize(result.scalar_one_or_none())
                self._trial_ends_at[user_id] = trial_ends_at

        return trial_ends_at is not None and trial_ends_at > now


    async def load_trial_ends_at(self, user_id: UUID) -> None:
        async with self._database_client() as session:
            result = await session.execute(select(User.trial_ends_at).where(User.id == user_id.hex))
            self._trial_ends_at[user_id] = self._normalize(result.scalar_one_or_none())


    @staticmethod
    def _normalize(trial_ends_at: datetime | None) -> datetime | None:
        if trial_ends_at is not None and trial_ends_at.tzinfo is None:
            return trial_ends_at.replace(tzinfo=timezone.utc)
        return trial_ends_at


    async def synchronize_websocket(self, exchange: str) -> None:
        automations = await self._cache_client.smembers(f"{CacheKeys.ALL_ACTIVATED_AUTOMATION}")
        activated: list[UUID] = []
        for automation in automations:
            parsed = json.loads(automation)
            if parsed.get("exchange") == exchange:
                activated.append(UUID(parsed["user_id"]))
        self._all_activated_automations = activated

        if activated and self._database_client is not None:
            async with self._database_client() as session:
                result = await session.execute(
                    select(User.id, User.trial_ends_at).where(User.id.in_([uid.hex for uid in activated]))
                )
                self._trial_ends_at = {
                    UUID(str(row.id)): self._normalize(row.trial_ends_at)
                    for row in result.all()
                }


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
        """Remove a automação do usuário do websocket e publica STOPPED para a Django."""
        self.remove_activated_automation(user_id)
        member = json.dumps({"exchange": exchange, "user_id": str(user_id)})
        await self._cache_client.srem(f"{CacheKeys.ALL_ACTIVATED_AUTOMATION}", member)
        payload = {"type": AutomationEvent.STOPPED, "user_id": str(user_id), "exchange": exchange}
        await self._cache_client.publish(Channel.AUTOMATION, json.dumps(payload))


    async def save_btc_price(self, btc_usd_price: Decimal) -> None:
        await self._cache_client.set("BTC_USD_PRICE", str(btc_usd_price), ex=300)
        print("SALVANDO PREÇO BTC USD")


class AutomationRepository:

    def __init__(self, cache_client: async_redis.Redis, database_client: async_sessionmaker[AsyncSession], client: BlofinClient | None = None) -> None:
        self._cache_client = cache_client
        self._database_client = database_client
        self._client = client or BlofinClient()

        self._configurations: dict[UUID, ConfigurationDTO] = {}
        self._credentials: dict[UUID, CredentialsDTO] = {}
        self._open_positions: dict[UUID, list[OpenOrderDTO]] = {}
        self._total_balance_available: dict[UUID, Decimal] = {}

    async def get_paid_or_processed_invoice(self, user_id: UUID) -> bool:
        now = datetime.now(timezone.utc)
        async with self._database_client() as session:
            result = await session.execute(
                select(Invoice.user_id)
                .where(
                    Invoice.user_id == user_id.hex,
                    Invoice.payment_status.in_((PaymentStatus.PAID, PaymentStatus.PROCESSED)),
                    Invoice.expires_at > now,
                )
                .limit(1)
            )
        return result.first() is not None

    async def has_active_trial(self, user_id: UUID) -> bool:

        now = datetime.now(timezone.utc)

        async with self._database_client() as session:
            result = await session.execute(select(User.trial_ends_at).where(User.id == user_id.hex))
            trial_ends_at = result.scalar_one_or_none()

        if trial_ends_at is None:
            return False

        if trial_ends_at.tzinfo is None:
            trial_ends_at = trial_ends_at.replace(tzinfo=timezone.utc)

        return trial_ends_at > now

    async def get_all_open_positions(self, user_id: UUID, credentials: CredentialsDTO, current_price: Decimal) -> list[OpenOrderDTO]:

        open_positions = self._open_positions.get(user_id)

        if open_positions is None:
            open_positions = await self._client.get_open_positions(credentials)
            self._open_positions[user_id] = open_positions
            self.update_up_and_down_references(user_id, open_positions, current_price)
            await self.save_total_margin_exposed(user_id, open_positions)
            await self.save_count_of_open_orders(user_id, open_positions)

            print(f"Ordens buscadas na exchange | Usuário: {user_id} | Quantidade: {len(open_positions)}")

        return open_positions


    async def get_requirements(self, user_id: UUID) -> tuple[CredentialsDTO, ConfigurationDTO]:

        credentials = self._credentials.get(user_id)
        configuration = self._configurations.get(user_id)

        if credentials is None or configuration is None:
            raw = cast(dict[str, str], await self._cache_client.hgetall(f"{CacheKeys.AUTOMATION_CREDENTIALS}:{Exchange.BLOFIN}:{user_id}"))
            credentials = CredentialsDTO(**raw)
            self._credentials[user_id] = credentials
            print(f"CREDENCIAIS BUSCADAS COM SUCESSO")

            raw = cast(dict[str, str], await self._cache_client.hgetall(f"{CacheKeys.AUTOMATION_CONFIGURATION}:{Exchange.BLOFIN}:{user_id}"))
            configuration = self._build_configuration_from_raw(raw)
            self._configurations[user_id] = configuration
            print(f"CONFIGURACAO BUSCADAS COM SUCESSO")

        return credentials, configuration


    async def get_wallet_balance(self, user_id: UUID, credentials: CredentialsDTO, open_positions: list[OpenOrderDTO]) -> Decimal:

        total_balance_available = self._total_balance_available.get(user_id)

        if total_balance_available is None:
            balance_available, total_balance = await self._client.get_btc_balance(credentials)
            await self.save_total_balance(user_id, total_balance)
            await self.save_total_balance_available(user_id, balance_available)
            return balance_available

        return total_balance_available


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

        total = sum((position.margin_used for position in positions), Decimal("0"))

        if total:
            await self._cache_client.hset(
                f"{DashboardOverview.KEY_DASHBOARD_OVERVIEW}:{user_id}",
                DashboardOverview.TOTAL_MARGIN_EXPOSE,
                str(int(total * Decimal(10**8))),
            )


    async def save_count_of_open_orders(self, user_id: UUID, positions: list[OpenOrderDTO]) -> None:
        await self._cache_client.hset(
            f"{DashboardOverview.KEY_DASHBOARD_OVERVIEW}:{user_id}",
            DashboardOverview.COUNT_OPEN_ORDERS,
            str(len(positions)),
        )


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
            print(f"❌ {type(error).__name__}: {error} | Arquivo: {trace.filename}:{trace.lineno}:1")

            logger.error(f"❌ ERRO AO SALVAR FECHAMENTO DE ORDEM!",
                extra={
                    "error": f"{type(error).__name__}: {error} | Arquivo: {trace.filename}:{trace.lineno}:1"
                }
            )


    async def save_total_balance(self, user_id: UUID, total_balance: Decimal) -> None:

        await self._cache_client.hset(
            f"{DashboardOverview.KEY_DASHBOARD_OVERVIEW}:{user_id}",
            DashboardOverview.TOTAL_BALANCE,
            str(int(total_balance * Decimal(10**8))),
        )


    async def save_total_balance_available(self, user_id: UUID, balance_available: Decimal) -> None:

        self._total_balance_available[user_id] = balance_available

        await self._cache_client.hset(
            f"{DashboardOverview.KEY_DASHBOARD_OVERVIEW}:{user_id}",
            DashboardOverview.TOTAL_BALANCE_AVAILABLE,
            str(int(balance_available * Decimal(10**8))),
        )


    async def update_total_balance_available(self, user_id: UUID, balance_available: Decimal, delta: Decimal) -> None:

        balance_available = balance_available + delta
        self._total_balance_available[user_id] = balance_available

        await self._cache_client.hset(
            f"{DashboardOverview.KEY_DASHBOARD_OVERVIEW}:{user_id}",
            DashboardOverview.TOTAL_BALANCE_AVAILABLE,
            str(int(balance_available * Decimal(10**8))),
        )


    def update_up_and_down_references(self, user_id: UUID, positions: list[OpenOrderDTO], current_price: Decimal) -> None:

        configuration = self._configurations.get(user_id)

        if configuration:
            if positions:
                configuration.last_buy_up = max(position.entry_price for position in positions)
                configuration.last_buy_down = min(position.entry_price for position in positions)

            else:
                configuration.last_buy_up = current_price
                configuration.last_buy_down = current_price

            print(f"REFERENCIAS ATUALIZADAS COM SUCESSO | UP: {configuration.last_buy_up} | DOWN: {configuration.last_buy_down}")


    def add_open_order(self, user_id: UUID, position: OpenOrderDTO) -> None:
        self._open_positions.setdefault(user_id, []).append(position)


    def remove_closed_order(self, positions: list[OpenOrderDTO], order_id: str) -> None:
        for position in positions:
            if position.order_id == order_id:
                positions.remove(position)
                return


    def clear_user_memory_state(self, user_id: UUID) -> None:
        self._configurations.pop(user_id, None)
        self._credentials.pop(user_id, None)
        self._open_positions.pop(user_id, None)
        self._total_balance_available.pop(user_id, None)


    def _build_configuration_from_raw(self, raw: dict[str, str]) -> ConfigurationDTO:
        return ConfigurationDTO(
            margin_usd=int(raw["margin_usd"]),
            leverage=int(raw["leverage"]),
            percentage_profit=Decimal(raw.get("percentage_profit") or "0.1"),
            buy_variation=Decimal(raw.get("buy_variation") or "300"),
            last_buy_up=Decimal(raw.get("last_buy_up") or "0"),
            last_buy_down=Decimal(raw.get("last_buy_down") or "0"),
        )
