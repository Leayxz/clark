from typing import Protocol
from decimal import Decimal

from ..dtos import DeflowExchangeDTO
from ..errors import Error


class DeflowExchangeProtocol(Protocol):

    def create_deposit_pix(self, user_id: str, amount: Decimal, payment) -> DeflowExchangeDTO | Error: ...
