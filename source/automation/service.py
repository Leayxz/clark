from decimal import Decimal
from uuid import UUID

from ..dtos import BFBuyOrderDTO, BFPosition, ConfigurationDTO, EvaluateParamsDTO
from ..notifier.interfaces import NotifierProtocol
from ..telemetry.logging import logger
from .providers.blofin import BlofinPerpClient
from .repository import AutomationRepository

GRID_VARIATION = Decimal("0.007")
TAXA_TAKER_BLOFIN = Decimal("0.0006")


def _fee_btc(margin_btc: Decimal, leverage: int) -> Decimal:
    """Taxa taker em BTC sobre a margem da posição (0,06% por perna)."""
    return margin_btc * TAXA_TAKER_BLOFIN


class AutomationService:

    def __init__(self, repository: AutomationRepository, client: BlofinPerpClient, notifier: NotifierProtocol) -> None:
        self._repository = repository
        self._client = client
        self._notifier = notifier
        self._buy_orders: dict[str, BFBuyOrderDTO] = {}

    async def setup_blofin_account(self, user_id: UUID) -> None:

        credentials, configuration = await self._repository.get_requirements(user_id)

        await self._client.set_position_mode(credentials)
        await self._client.set_leverage(credentials, configuration.leverage)
        logger.info("⚙️ BloFin perp configurada", extra={"user_id": user_id, "leverage": configuration.leverage})


    async def execute_automation(self, user_id: UUID, current_price: Decimal) -> None:
        credentials, configuration = await self._repository.get_requirements(user_id)
        configuration.user_wallet_balance = await self._repository.get_wallet_balance(user_id, credentials)
        open_positions = await self._repository.get_all_open_positions(user_id, credentials, current_price)

        params = EvaluateParamsDTO(
            user_id=user_id,
            credentials=credentials,
            configuration=configuration,
            current_price=current_price,
            open_positions=open_positions,
        )

        await self._evaluate_buy_condition(params)
        await self._evaluate_sell_condition(params)


    async def _evaluate_buy_condition(self, params: EvaluateParamsDTO) -> None:
        """Compra 1 contrato (US$1 de notional) quando o preço toca um dos dois gatilhos."""
        triggered = (
            params.current_price >= params.configuration.last_buy_up * (Decimal("1") + GRID_VARIATION)
            or params.current_price <= params.configuration.last_buy_down * (Decimal("1") - GRID_VARIATION)
        )
        if not triggered:
            return

        if not self._user_should_have_margin(params.configuration, params.current_price):
            return

        size = params.configuration.margin_used
        buy_order = await self._client.open_purchase_order(params.user_id, params.credentials, size)
        self._buy_orders[buy_order.position_id] = buy_order

        margin_btc = buy_order.margin_btc
        position = BFPosition(
            position_id=buy_order.position_id,
            entry_price=buy_order.entry_price,
            size=buy_order.size,
            margin_btc=buy_order.margin_btc,
            opened_at_ms=buy_order.opened_at_ms,
        )

        self._repository.add_open_position(params.user_id, position)
        await self._repository.update_user_balance(params.user_id, margin_btc, is_buy=True)
        await self._repository.update_dashboard_overview(params.user_id, True)
        await self._notifier.send_buy_message(buy_order.entry_price, len(params.open_positions))

        logger.info(
            "🟢 Compra na BloFin perp registrada",
            extra={
                "user_id": params.user_id,
                "position_id": position.position_id,
                "price": str(buy_order.entry_price),
                "contracts": str(buy_order.size),
                "fee_btc": str(_fee_btc(margin_btc, params.configuration.leverage)),
                "margin_btc": str(position.margin_btc),
            },
        )

    async def _evaluate_sell_condition(self, params: EvaluateParamsDTO) -> None:
        """Vende por posição: cada posição tem sua própria entrada e seu próprio alvo de +0,7%."""
        
        for position in params.open_positions.copy():
            
            if params.current_price >= position.entry_price * (Decimal("1") + GRID_VARIATION):
                buy_order = self._buy_orders.get(position.position_id)
                if buy_order is None:
                    buy_order = BFBuyOrderDTO(
                        position_id=position.position_id,
                        entry_price=position.entry_price,
                        size=position.size,
                        margin_btc=position.margin_btc,
                        entry_fee_btc=Decimal("0"),
                        opened_at_ms=0,
                    )
                sell_order = await self._client.close_profitable_order(
                    params.user_id, params.credentials, buy_order
                )

                self._repository.remove_closed_position(params.user_id, position.position_id)
                await self._repository.update_user_balance(params.user_id, position.margin_btc, is_buy=False, profit=sell_order.profit)
                await self._repository.update_dashboard_overview(params.user_id, False)
                await self._repository.save_closed_position(
                    params.user_id, position, closed_at_ms=sell_order.closed_at_ms, profit_btc=sell_order.profit, fees_btc=sell_order.fees_btc,
                )
                await self._notifier.send_sell_message(sell_order.profit, len(params.open_positions), params.user_id)

                logger.info(
                    "💰 Venda na BloFin perp registrada",
                    extra={
                        "user_id": params.user_id,
                        "position_id": position.position_id,
                        "exit_price": str(sell_order.exit_price),
                        "fill_pnl_btc": str(sell_order.profit + sell_order.fees_btc),
                        "entry_fee_btc": str(buy_order.entry_fee_btc),
                        "exit_fee_btc": str(sell_order.fees_btc - buy_order.entry_fee_btc),
                        "net_btc": str(sell_order.profit),
                    },
                )

    def _user_should_have_margin(self, configuration: ConfigurationDTO, current_price: Decimal) -> bool:
        if configuration.margin_used < 1:
            return False
        margin_btc = configuration.margin_used / (current_price * configuration.leverage)
        return margin_btc <= configuration.user_wallet_balance
