import asyncio
from decimal import Decimal
from uuid import UUID

from telebot import TeleBot

from ..configurations import TelegramKeys
from .repository import AutomationRepository


class Telegram:

    def __init__(self, repository: AutomationRepository) -> None:
        self._telebot = TeleBot(TelegramKeys.TELEBOT)
        self._chat_id = TelegramKeys.CHAT_ID
        self._repository = repository


    async def send_buy_message(self, price: Decimal, open_positions_count: int) -> None:

        message = (
            f"🟢 Nova Compra Realizada\n\n"
            f"Entrada: {price}\n"
            f"Ordens Abertas: {open_positions_count}"
        )

        await asyncio.to_thread(self._telebot.send_message, self._chat_id, message)


    async def send_sell_message(self, profit: int, open_positions_count: int, user_id: UUID) -> None:

        closed_orders_today = await self._repository.get_closed_orders_today(user_id)

        message = (
            f"🟡 Nova Ordem Vendida\n\n"
            f"Lucro Líquido: {profit}\n"
            f"Ordens Abertas: {open_positions_count}\n"
            f"💰 Ordens Fechadas Hoje: {closed_orders_today}"
        )

        await asyncio.to_thread(self._telebot.send_message, self._chat_id, message)
