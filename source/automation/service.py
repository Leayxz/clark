from decimal import Decimal
from uuid import UUID

from ..dtos import EvaluateParamsDTO
from ..telemetry.logging import logger
from ..constants import Blofin
from .interfaces import NotifierProtocol
from .providers.blofin import BlofinClient
from .repository import AutomationRepository


class AutomationService:

    def __init__(self, repository: AutomationRepository, client: BlofinClient, notifier: NotifierProtocol) -> None:
        self._repository = repository
        self._client = client
        self._notifier = notifier


    async def setup_blofin_account(self, user_id: UUID) -> None:

        credentials, configuration = await self._repository.get_requirements(user_id)
        await self._client.set_position_mode(credentials)
        await self._client.set_leverage(credentials, configuration.leverage)
        logger.info("⚙️ BloFin perp configurada", extra={"user_id": user_id, "leverage": configuration.leverage})


    async def execute_automation(self, user_id: UUID, current_price: Decimal) -> None:

        credentials, configuration = await self._repository.get_requirements(user_id)
        open_positions = await self._repository.get_all_open_positions(user_id, credentials, current_price)
        configuration.total_balance_available = await self._repository.get_wallet_balance(user_id, credentials, open_positions)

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

        triggered = (
            params.current_price >= params.configuration.last_buy_up + params.configuration.buy_variation
            or params.current_price <= params.configuration.last_buy_down - params.configuration.buy_variation
        )

        if triggered:

            if not self._user_should_have_margin(params):
                return

            position = await self._client.open_purchase_order(params.user_id, params.credentials, params.configuration.margin_usd)

            self._repository.add_open_order(params.user_id, position)
            self._repository.update_up_and_down_references(params.user_id, params.open_positions, params.current_price)
            await self._repository.save_total_margin_exposed(params.user_id, params.open_positions)
            await self._repository.save_count_of_open_orders(params.user_id, params.open_positions)
            await self._repository.update_total_balance_available(params.user_id, params.configuration.total_balance_available, -position.margin_used)
            await self._notifier.send_buy_message(position.entry_price, len(params.open_positions))


    async def _evaluate_sell_condition(self, params: EvaluateParamsDTO) -> None:

        for position in params.open_positions.copy():

            if params.current_price >= position.entry_price * (Decimal("1") + params.configuration.percentage_profit + Blofin.TAX_ROUNDTRIP):

                closed_order = await self._client.close_profitable_order(params.user_id, params.credentials, position.order_id)

                self._repository.remove_closed_order(params.open_positions, position.order_id)
                self._repository.update_up_and_down_references(params.user_id, params.open_positions, params.current_price)
                await self._repository.save_closed_order(closed_order)
                await self._repository.save_count_of_open_orders(params.user_id, params.open_positions)
                await self._repository.update_total_balance_available(params.user_id, params.configuration.total_balance_available, position.margin_used)
                await self._repository.save_total_margin_exposed(params.user_id, params.open_positions)
                await self._notifier.send_sell_message(closed_order.profit, len(params.open_positions), params.user_id)


    async def ensure_user_has_automation_access(self, user_id: UUID) -> bool:
        if await self._repository.get_paid_or_processed_invoice(user_id): return True
        if await self._repository.has_active_trial(user_id): return True
        return False


    def _user_should_have_margin(self, params: EvaluateParamsDTO) -> bool:
        if params.configuration.margin_usd < 1: return False
        margin_btc = params.configuration.margin_usd / (params.current_price * params.configuration.leverage)
        return margin_btc <= params.configuration.total_balance_available
