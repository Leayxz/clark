import asyncio
import uuid
from collections.abc import AsyncIterator
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from lnmarkets_sdk.rest.v3.http.client import (
    APIAuthContext,
    APIClientConfig,
    LNMClient as SDKLNMClient,
)
from lnmarkets_sdk.rest.v3.models.account import Account
from lnmarkets_sdk.rest.v3.models.perp import (
    PerpMarketKey,
    PerpOrder,
    PerpTradeParams,
)
from typing import AsyncGenerator, Literal

from lnmarkets_sdk.stream.v1 import (
    StreamClientConfig,
    create_stream_client,
)
from lnmarkets_sdk.stream.v1.models import SubscribeParams

from ...dtos import ClosedOrderDTO, CredentialsDTO, OpenOrderDTO, EvaluateParamsDTO
from ...telemetry.logging import logger
from ...telemetry.tracing import tracer
from ..interfaces import ExchangeClient

BTC_USD_MARKET = PerpMarketKey(instrument="inverse_perp", pair="btc_usd")
TICKER_TOPIC = "futures/inverse/btc_usd/ticker"

SATS_PER_BTC = Decimal(100_000_000)


class LNMConstants:
    DEFAULT_LEVERAGE = 10
    HTTP_TIMEOUT_SECONDS = 60
    WS_PING_INTERVAL_SECONDS = 30


class LNMAPIError(Exception):
    """Erro da API LN Markets: falha de autenticação, transporte ou regra de negocio."""


class LNMConfig:
    """Configuracao de rede da LN Markets.

    Permite alternar entre signet (testnet) e mainnet simplesmente
    trocando a instancia da classe, sem espalhar URLs pelo codigo.
    """

    def __init__(self, network: Literal["mainnet", "signet"] = "signet") -> None:

        self.network: Literal["mainnet", "signet"] = network

        if network == "mainnet":
            self.base_url = "https://api.lnmarkets.com/v3/"

        else:
            self.base_url = "https://api.signet.lnmarkets.com/v3/"

    @property
    def is_signet(self) -> bool:
        return self.network == "signet"


class LNMClient(ExchangeClient):
    """Client REST v3 e Stream da LN Markets para o Clark.

    A LN Markets e custodial: cada chamada autenticada leva as credenciais
    do usuario (CredentialsDTO). A base URL deriva da rede configurada em
    LNMConfig, permitindo apontar para o signet nos testes e para a
    mainnet em producao.
    """

    def __init__(self, *, config: LNMConfig | None = None) -> None:
        self._config = config or LNMConfig()

    async def __aenter__(self) -> "LNMClient":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.close()

    async def close(self) -> None:
        """Fecha o cliente HTTP subjacente, se houver.

        Cada chamada cria um novo cliente SDK, nao ha estado persistente
        para limpar aqui.
        """
        return None

    @staticmethod
    def _sats(value) -> int:
        return int(Decimal(str(value))) if value not in (None, "") else 0

    @staticmethod
    def _utc_now_ms() -> int:
        return int(datetime.now(tz=timezone.utc).timestamp() * 1000)

    @staticmethod
    def _parse_opened_at(value) -> int:
        """Converte created_at da trade para int (ms), lidando com vários tipos."""
        if value is None:
            return 0
        if isinstance(value, (int, float)):
            return int(value)
        try:
            return int(Decimal(str(value)))
        except Exception:
            return 0



    async def set_position_mode(self, credentials: CredentialsDTO) -> dict:
        """LN Markets /perp não expõe set_position_mode; margem é definida por ordem."""
        logger.warning(
            "LN Markets /perp não expõe set_position_mode; margem é definida por ordem."
        )
        return {}

    async def set_leverage(self, credentials: CredentialsDTO, leverage: int) -> dict:
        """LN Markets /perp não expõe set_leverage; alavancagem é definida por ordem."""
        logger.warning(
            "LN Markets /perp não expõe set_leverage; alavancagem é definida por ordem."
        )
        return {}


    async def get_balance_available(self, credentials: CredentialsDTO) -> tuple[int, int]:
        """
        username='fit-peerage-3615'
        synthetic_usd_balance=0
        balance=998008
        fee_tier=0
        email='Exemplo@hotmail.com'
        id='768561b4-6a34-4332-bb1a-8542bbd843ee'
        linking_public_key=None
        """

        with tracer.start_as_current_span("clients.lnmarkets.get_wallet_balance"):

            auth = APIAuthContext(key=credentials.api_key, secret=credentials.secret_key, passphrase=credentials.passphrase)
            config = APIClientConfig(authentication=auth, network=self._config.network, timeout=LNMConstants.HTTP_TIMEOUT_SECONDS)

            async with SDKLNMClient(config) as client:
                account: Account = await client.account.get_account()
                balance_available = self._sats(account.balance)

            logger.info("💰 Saldo LN Markets consultado",
                extra={
                    "balance_sats": str(balance_available),
                    "synthetic_usd_balance": str(account.synthetic_usd_balance),
                },
            )

            print(f"💰 Saldo LN Markets: {balance_available} sats")
            return balance_available, balance_available

    async def open_purchase_order(self, params: EvaluateParamsDTO) -> OpenOrderDTO:

        with tracer.start_as_current_span("clients.lnmarkets.open_purchase_order"):

            auth = APIAuthContext(key=params.credentials.api_key, secret=params.credentials.secret_key, passphrase=params.credentials.passphrase)
            config = APIClientConfig(authentication=auth, network=self._config.network, timeout=LNMConstants.HTTP_TIMEOUT_SECONDS)

            async with SDKLNMClient(config) as client:

                # Preco atual do BTC para converter margin_usd em satoshis.
                ticker = await client.perp.get_ticker(BTC_USD_MARKET)
                btc_price = Decimal(str(ticker.mark))
                if btc_price <= 0:
                    raise LNMAPIError("LN Markets nao retornou preco valido do BTC para dimensionar a ordem.")

                margin_usd = Decimal(str(params.configuration.margin_usd))
                margin_sats = int((margin_usd / btc_price) * SATS_PER_BTC)
                if margin_sats < 1:
                    raise LNMAPIError(
                        f"Margem calculada ({margin_sats} sats) abaixo do minimo de 1 sat para "
                        f"{margin_usd} USD a preco {btc_price}."
                    )

                opened = await client.perp.isolated.new_trade(
                    PerpOrder(
                        **BTC_USD_MARKET.model_dump(),
                        type="market",
                        side="buy",
                        margin=margin_sats,
                        leverage=params.configuration.leverage,
                        client_id=str(uuid.uuid4()),
                    )
                )

            entry_price = Decimal(str(opened.price or opened.entry_price or 0))
            margin_used = int(opened.margin or margin_sats)

            position = OpenOrderDTO(
                order_id=str(opened.id),
                entry_price=entry_price,
                balance_exposed=margin_used,
            )

            logger.info(
                "💵 Compra LN Markets executada",
                extra={
                    "user_id": params.user_id,
                    "position_id": position.order_id,
                    "price": str(position.entry_price),
                    "margin_used": str(position.balance_exposed),
                    "leverage": params.configuration.leverage,
                },
            )

            print(f"💵 Nova compra LN Markets realizada | Preço: {position.entry_price}")
            return position

    async def close_profitable_order(
        self,
        user_id: UUID,
        credentials: CredentialsDTO,
        position_id: str,
    ) -> ClosedOrderDTO:
        """Fecha a posicao de `position_id` na LN Markets.

        O fechamento e feito pelo id recebido, sem validacao de lucro:
        recebeu o id, fechou a ordem.
        """
        with tracer.start_as_current_span("clients.lnmarkets.close_profitable_order"):
            close_started_ms = self._utc_now_ms()
            api_key = str(credentials.api_key).strip()
            secret_key = str(credentials.secret_key).strip()
            passphrase = str(credentials.passphrase or "").strip()

            auth = APIAuthContext(key=api_key, secret=secret_key, passphrase=passphrase)
            config = APIClientConfig(authentication=auth, network=self._config.network, timeout=LNMConstants.HTTP_TIMEOUT_SECONDS)
            client = SDKLNMClient(config)
            async with client:

                closed = await client.perp.isolated.close(
                    PerpTradeParams(
                        id=position_id,
                        **BTC_USD_MARKET.model_dump(),
                    )
                )

            exit_price = Decimal(str(closed.exit_price or closed.price or 0))
            pl = Decimal(str(closed.pl or 0))
            closed_at = datetime.fromtimestamp(close_started_ms / 1000, tz=timezone.utc)

            closed_order = ClosedOrderDTO(
                user_id=user_id,
                order_id=position_id,
                closed_at=closed_at,
                profit=pl,
                fees=Decimal("0"),
                exit_price=exit_price,
            )

            logger.info(
                "💰 Venda LN Markets registrada",
                extra={
                    "user_id": user_id,
                    "position_id": closed_order.order_id,
                    "exit_price": str(closed_order.exit_price),
                    "pl": str(closed_order.profit),
                },
            )
            print(f"💰 Venda LN Markets realizada | Preço: {closed_order.exit_price}")
            return closed_order

    async def get_open_orders(self, credentials: CredentialsDTO) -> list[OpenOrderDTO]:
        """
        [PerpRunningTradeRead(
            canceled=False,
            closed=False,
            closed_at=None,
            closing_fee=0,
            created_at='2026-12-17T18:24:52.559Z',

            margin=1952,
            entry_margin=1952,

            entry_price=46098,
            entry_btc_price=46098,

            exit_price=None,
            filled_at='2026-12-17T18:24:52.559Z',
            id='197e4693-347e-4057-a118-d3723af4d9d8',
            leverage=10,
            liquidation=41908,
            maintenance_margin=21,
            open=False,
            opening_fee=19,
            pl=-2,
            price=46098,
            quantity=9,
            running=True,
            side='buy',
            stoploss=0,
            stoploss_trailing_distance=0,
            sum_cash_in_margin=0,
            sum_cash_in_pl=0,
            sum_funding_fees=0,
            takeprofit=0,
            type='market',
            client_id='02e5bce1-eb6f-489f-848b-28083498d855',
            instrument='inverse_perp', pair='btc_usd', entry_notional_usd=9, exit_notional_usd=None,
            sum_quanto_adjustment_fees=0, label=None)]
        """

        with tracer.start_as_current_span("clients.lnmarkets.get_open_orders"):

            auth = APIAuthContext(key=credentials.api_key, secret=credentials.secret_key, passphrase=credentials.passphrase)
            config = APIClientConfig(authentication=auth, network=self._config.network, timeout=LNMConstants.HTTP_TIMEOUT_SECONDS)

            async with SDKLNMClient(config) as client:
                orders = await client.perp.isolated.get_running_trades()

            positions: list[OpenOrderDTO] = []

            positions = [
                OpenOrderDTO(
                    order_id=str(order.id), 
                    entry_price=Decimal(str(order.entry_price)), 
                    balance_exposed=int(order.margin))
                    for order in orders
            ]

            print(f"📊 ORDENS BUSCADAS NA EXCHANGE:::::::::::::::::::::::::::::: {len(positions)}")
            return positions

    async def listen_ticket(self) -> AsyncGenerator[Decimal, None]:
        """Emite o preco do BTC em tempo real via Stream v1 da LN Markets.

        Assina o topico `futures/inverse/btc_usd/ticker` e yield o preço
        (mark) sempre que uma nova mensagem chega.
        """
        config = StreamClientConfig(network=self._config.network)
        stream = create_stream_client(config)

        queue: asyncio.Queue[Decimal] = asyncio.Queue()

        def on_ticker(data: dict) -> None:
            mark = data.get("mark") or data.get("lastPrice") or data.get("price")
            if mark is not None:
                try:
                    queue.put_nowait(Decimal(str(mark)))
                except Exception:  # noqa: BLE001 - ignora payload invalido
                    logger.debug("LNM listen_ticket payload invalido: %s", data)

        stream.on(TICKER_TOPIC, on_ticker)

        await stream.connect()
        await stream.subscription.subscribe(
            SubscribeParams(topics=[TICKER_TOPIC])
        )

        try:
            while True:
                price = await queue.get()
                print(f"💹 LNM: {price}")
                yield price
        finally:
            await stream.close()