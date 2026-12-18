from decimal import Decimal
from uuid import UUID

from ..dtos import CredentialsDTO, EvaluateParamsDTO
from ..telemetry.logging import logger
from ..constants import Exchange
from .interfaces import ExchangeClient, NotifierProtocol
from .repository import AutomationRepository


class AutomationService:

    def __init__(self, repository: AutomationRepository, client: ExchangeClient, notifier: NotifierProtocol, roundtrip_tax: Decimal) -> None:
        self._repository = repository
        self._client = client
        self._notifier = notifier
        self._roundtrip_tax: Decimal = roundtrip_tax

    async def execute_automation(self, user_id: UUID, current_price: Decimal) -> None:

        credentials, configuration = await self._repository.get_requirements(user_id)
        open_positions = await self._repository.get_open_orders(user_id, credentials, current_price)
        balance_available = await self._repository.get_balance_available(user_id, credentials)

        params = EvaluateParamsDTO(
            user_id=user_id,
            credentials=credentials,
            configuration=configuration,
            current_price=current_price,
            open_positions=open_positions,
            balance_available=balance_available,
        )

        await self._evaluate_buy_condition(params)
        await self._evaluate_sell_condition(params)


    async def _evaluate_buy_condition(self, params: EvaluateParamsDTO) -> None:

        triggered = (
            params.current_price >= params.configuration.last_buy_up + params.configuration.buy_variation
            or params.current_price <= params.configuration.last_buy_down - params.configuration.buy_variation
        )

        if triggered and self._user_should_have_margin(params):
            position = await self._client.open_purchase_order(params.user_id, params.credentials, params.configuration.margin_usd)

            self._repository.add_open_order(params.user_id, position)
            self._repository.update_up_and_down_references(params.user_id, params.current_price)
            await self._repository.save_total_margin_exposed(params.user_id, params.open_positions)
            await self._repository.save_count_of_open_orders(params.user_id, params.open_positions)
            await self._repository.update_total_balance_available(params.user_id, params.balance_available, -position.balance_exposed)
            await self._notifier.send_buy_message(position.entry_price, len(params.open_positions))


    async def _evaluate_sell_condition(self, params: EvaluateParamsDTO) -> None:

        for position in params.open_positions.copy():

            if params.current_price >= position.entry_price * (Decimal("1") + params.configuration.percentage_profit + self._roundtrip_tax):

                closed_order = await self._client.close_profitable_order(params.user_id, params.credentials, position.order_id)

                self._repository.remove_closed_order(params.open_positions, position.order_id)
                self._repository.update_up_and_down_references(params.user_id, params.current_price)
                await self._repository.save_closed_order(closed_order)
                await self._repository.save_total_margin_exposed(params.user_id, params.open_positions)
                await self._repository.save_count_of_open_orders(params.user_id, params.open_positions)
                await self._repository.update_total_balance_available(params.user_id, params.balance_available, position.balance_exposed)
                await self._notifier.send_sell_message(closed_order.profit, len(params.open_positions), params.user_id)


    async def ensure_user_has_automation_access(self, user_id: UUID) -> bool:
        if await self._repository.get_paid_or_processed_invoice(user_id): return True
        if await self._repository.has_active_trial(user_id): return True
        return False


    def _user_should_have_margin(self, params: EvaluateParamsDTO) -> bool:
        if params.configuration.margin_usd < 1: return False
        margin_exposed = params.configuration.margin_usd / (params.current_price * params.configuration.leverage)
        return True if margin_exposed <= params.balance_available else False
