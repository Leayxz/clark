from decimal import Decimal
from typing import Protocol
from uuid import UUID


class NotifierProtocol(Protocol):

    async def send_buy_message(self, price: Decimal, open_positions_count: int) -> None: ...
    async def send_sell_message(self, profit: Decimal, open_positions_count: int, user_id: UUID) -> None: ...
