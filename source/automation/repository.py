import json
from collections.abc import AsyncIterator
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import cast
from uuid import UUID

import redis.asyncio as async_redis
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from ..constants import ACTIVE_PAYMENT_STATUSES, CacheKeys
from ..dtos import BFPosition, ConfigurationDTO, CredentialsDTO
from ..events import AutomationEvent, Channel
from ..telemetry.logging import logger
from .models import ClosedOrder, Invoice, User
from .providers.blofin import BlofinClient


class WSUserStateRepository:
    """Repositório de estado em memória para automações websocket, generalizado por exchange."""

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
                select(Invoice.user_id).where(
                    Invoice.user_id == user_id.hex,
                    Invoice.payment_status.in_(ACTIVE_PAYMENT_STATUSES),
                    Invoice.expires_at > now,
                ).limit(1)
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


    async def deactivate(self, user_id: UUID, exchange: str) -> None:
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
    """
    Persistência do grid perp Coin-M da BloFin: configuração no Redis, posições em memória.

    Chaves próprias (não colidem com o spot nem com o legado em sats):
      - automation_credentials:{user_id} -> credenciais
      - automation_configuration:{user_id} -> ConfigurationDTO
      - user_balance_btc:{user_id}        -> saldo em BTC (available/exposed/total)

    O `ClosedOrder.profit`/`total_fees` são NUMERIC(10,3) — sem precisão para valores em BTC
    (0.0000154 BTC viraria 0.000). As linhas do perp gravam satoshis inteiros nesses campos;
    a verdade em BTC fica no Redis (posição) e no histórico da exchange.
    """

    EXCHANGE = "blofin_perp"
    BALANCE_KEY_BTC = "user_balance_btc"
    SATS_PER_BTC = Decimal("100000000")

    def __init__(self, cache_client: async_redis.Redis, database_client: async_sessionmaker[AsyncSession],
                 client: BlofinClient | None = None) -> None:
        self._cache_client = cache_client
        self._database_client = database_client
        self._client = client or BlofinClient()
        self._configurations: dict[UUID, ConfigurationDTO] = {}
        self._credentials: dict[UUID, CredentialsDTO] = {}
        self._open_positions: dict[UUID, list[BFPosition]] = {}
        self._wallet_balances: dict[UUID, Decimal] = {}


    def clear_user_memory_state(self, user_id: UUID) -> None:
        self._configurations.pop(user_id, None)
        self._credentials.pop(user_id, None)
        self._open_positions.pop(user_id, None)
        self._wallet_balances.pop(user_id, None)


    async def get_requirements(self, user_id: UUID) -> tuple[CredentialsDTO, ConfigurationDTO]:

        credentials = self._credentials.get(user_id)
        if credentials is None:
            raw = cast(dict[str, str], await self._cache_client.hgetall(f"{CacheKeys.AUTOMATION_CREDENTIALS}:{user_id}"))
            credentials = CredentialsDTO(**raw)
            self._credentials[user_id] = credentials

        configuration = self._configurations.get(user_id)
        if configuration is None:
            raw = cast(dict[str, str], await self._cache_client.hgetall(f"{CacheKeys.AUTOMATION_CONFIGURATION}:{user_id}"))
            configuration = ConfigurationDTO(
                marginUSD=int(raw["margin_usd"]),
                leverage=int(raw["leverage"]),
                last_buy_up=Decimal(raw.get("last_buy_up") or "0"),
                last_buy_down=Decimal(raw.get("last_buy_down") or "0"),
            )
            self._configurations[user_id] = configuration

        return credentials, configuration


    async def get_wallet_balance(self, user_id: UUID, credentials: CredentialsDTO) -> Decimal:

        balance = self._wallet_balances.get(user_id)

        if balance is None:
            balance = await self._client.get_btc_balance(credentials)
            self._wallet_balances[user_id] = balance
            await self._cache_client.hset(f"{self.BALANCE_KEY_BTC}:{user_id}", mapping={CacheKeys.BALANCE_AVAILABLE: str(balance)})

        return self._wallet_balances[user_id]


    async def get_all_open_positions(self, user_id: UUID, credentials: CredentialsDTO, current_price: Decimal) -> list[BFPosition]:
        positions = self._open_positions.get(user_id)

        if positions is None:
            remote_positions = await self._client.get_positions(credentials)
            positions = [
                BFPosition(
                    position_id=remote.position_id,
                    entry_price=remote.average_price,
                    size=remote.size,
                    margin_btc=remote.margin_btc,
                    profit=Decimal("0"),
                    opened_at_ms=remote.create_time_ms,
                )
                for remote in remote_positions
            ]
            self._open_positions[user_id] = positions

            total_margin_used = sum((position.margin_btc for position in positions), Decimal("0"))
            await self._cache_client.hset(f"{self.BALANCE_KEY_BTC}:{user_id}", CacheKeys.BALANCE_EXPOSED, str(total_margin_used))
            await self._cache_client.hset(
                f"{CacheKeys.DASHBOARD_ACCOUNT_OVERVIEW}:{user_id}",
                mapping={CacheKeys.DASHBOARD_OPEN_ORDERS_COUNT: len(positions)},
            )

        await self._refresh_grid_references(user_id, positions, current_price)

        return positions


    async def _refresh_grid_references(self, user_id: UUID, positions: list[BFPosition], current_price: Decimal) -> None:
        configuration = self._configurations.get(user_id)
        if configuration is None:
            configuration = (await self.get_requirements(user_id))[1]

        if positions:
            configuration.last_buy_up = max(position.entry_price for position in positions)
            configuration.last_buy_down = min(position.entry_price for position in positions)
        elif configuration.last_buy_up <= 0 or configuration.last_buy_down <= 0:
            configuration.last_buy_up = current_price
            configuration.last_buy_down = current_price


    def add_open_position(self, user_id: UUID, position: BFPosition) -> None:
        self._open_positions.setdefault(user_id, []).append(position)


    def remove_closed_position(self, user_id: UUID, position_id: str) -> None:
        positions = self._open_positions.get(user_id)
        if not positions:
            return
        for index, position in enumerate(positions):
            if position.position_id == position_id:
                positions.pop(index)
                return


    async def update_user_balance(self, user_id: UUID, margin_btc: Decimal, is_buy: bool, profit: Decimal = Decimal("0")) -> None:
        """
        Saldo em BTC na chave própria `user_balance_btc:{user_id}` (vision.md §5: sem USDT/USDC).
        Mesma semântica do spot: is_buy move margem de available para exposed; SELL devolve a
        margem + o lucro para available, baixa exposed e credita o lucro no total.
        """

        balance_key = f"{self.BALANCE_KEY_BTC}:{user_id}"
        wallet_balance = self._wallet_balances.setdefault(user_id, Decimal("0"))

        async with self._cache_client.pipeline(transaction=True) as pipe:

            if is_buy:
                pipe.hincrbyfloat(balance_key, CacheKeys.BALANCE_AVAILABLE, -float(margin_btc))
                pipe.hincrbyfloat(balance_key, CacheKeys.BALANCE_EXPOSED, float(margin_btc))
                wallet_balance -= margin_btc

            else:
                pipe.hincrbyfloat(balance_key, CacheKeys.BALANCE_AVAILABLE, float(margin_btc + profit))
                pipe.hincrbyfloat(balance_key, CacheKeys.BALANCE_EXPOSED, -float(margin_btc))
                pipe.hincrbyfloat(balance_key, CacheKeys.BALANCE_TOTAL, float(profit))
                wallet_balance += margin_btc + profit

            await pipe.execute()


    async def save_closed_position(self, user_id: UUID, position: BFPosition, *, closed_at_ms: int, profit_btc: Decimal, fees_btc: Decimal) -> None:
        """Registra o fechamento no SQLite (ClosedOrder em satoshis; o dashboard lê o histórico)."""

        closed_at = datetime.fromtimestamp(closed_at_ms / 1000, tz=timezone.utc) if closed_at_ms else datetime.now(timezone.utc)

        async with self._database_client.begin() as session:
            session.add(ClosedOrder(
                user_id=str(user_id),
                order_id=position.position_id,
                profit=self._to_sats(profit_btc),
                total_fees=self._to_sats(fees_btc),
                closed_at=closed_at,
            ))

        logger.info(
            "💾 Posição BloFin perp fechada",
            extra={"user_id": user_id, "position_id": position.position_id, "profit_btc": str(profit_btc), "fees_btc": str(fees_btc)},
        )


    async def update_dashboard_overview(self, user_id: UUID, is_buy: bool):

        if is_buy:
            await self._cache_client.hincrby(f"{CacheKeys.DASHBOARD_ACCOUNT_OVERVIEW}:{user_id}", CacheKeys.DASHBOARD_OPEN_ORDERS_COUNT, 1)

        else:
            await self._cache_client.hincrby(f"{CacheKeys.DASHBOARD_ACCOUNT_OVERVIEW}:{user_id}", CacheKeys.DASHBOARD_OPEN_ORDERS_COUNT, -1)


    @staticmethod
    def _to_sats(value_btc: Decimal) -> Decimal:
        """Converte BTC para satoshis inteiros (a coluna NUMERIC(10,3) não tem precisão para BTC)."""
        return (value_btc * AutomationRepository.SATS_PER_BTC).to_integral_value(rounding=ROUND_HALF_UP)


    async def closed_orders_today(self, user_id: UUID) -> int:

        today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

        query = (
            select(func.count(ClosedOrder.order_id))
            .where(ClosedOrder.user_id == str(user_id))
            .where(ClosedOrder.closed_at >= today_start)
        )

        async with self._database_client.begin() as session:
            result = await session.execute(query)

        return result.scalar() or 0
