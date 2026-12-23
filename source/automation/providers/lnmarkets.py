import asyncio

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from lnmarkets_sdk.rest.v3.http.client import APIAuthContext, APIClientConfig, LNMClient as SDKLNMClient
from lnmarkets_sdk.rest.v3.models.account import Account
from lnmarkets_sdk.rest.v3.models.perp import PerpOrder, PerpTradeParams
from typing import AsyncGenerator, Literal

from lnmarkets_sdk.stream.v1 import StreamClientConfig, create_stream_client
from lnmarkets_sdk.stream.v1.models import SubscribeParams

from ...dtos import ClosedOrderDTO, CredentialsDTO, OpenOrderDTO, EvaluateParamsDTO
from ...telemetry.logging import logger
from ...telemetry.tracing import tracer
from ..interfaces import ExchangeClient


class LNMConstants:
    HTTP_TIMEOUT_SECONDS = 60
    TICKER_TOPIC = "futures/inverse/btc_usd/ticker"


class LNMConfig:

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


    async def get_open_orders(self, credentials: CredentialsDTO) -> list[OpenOrderDTO]:
        """
        [
        PerpRunningTradeRead(
            canceled=False,
            closed=False,
            closed_at=None,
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
            closing_fee=0,
            sum_funding_fees=0,
            sum_quanto_adjustment_fees=0, label=None)

            pl=-2,
            price=46098,
            quantity=9,
            running=True,
            side='buy',
            stoploss=0,
            stoploss_trailing_distance=0,
            sum_cash_in_margin=0,
            sum_cash_in_pl=0,
            takeprofit=0,
            type='market',
            client_id='02e5bce1-eb6f-489f-848b-28083498d855',
            instrument='inverse_perp', pair='btc_usd', entry_notional_usd=9, exit_notional_usd=None,
        ]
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
                    balance_exposed=int(order.margin + order.maintenance_margin)
                )
                for order in orders
            ]


            print(f"📊 ORDENS BUSCADAS NA EXCHANGE:::::::::::::::::::::::::::::: {len(positions)}")
            return positions


    async def get_balance_available(self, credentials: CredentialsDTO) -> int:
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

            logger.info("💰 Saldo LN Markets consultado",
                extra={
                    "balance_sats": str(int(account.balance)),
                    "synthetic_usd_balance": str(account.synthetic_usd_balance),
                },
            )

            print(f"💰 Saldo LN Markets: {int(account.balance)} sats")
            return int(account.balance)


    async def open_purchase_order(self, params: EvaluateParamsDTO) -> OpenOrderDTO:
        """
        EXEMPLO:
        canceled=False
        closed=False
        closed_at=None
        created_at='2026-12-23T17:24:43.539Z'
        entry_price=46974
        exit_price=None
        filled_at='2026-12-23T17:24:43.539Z'
        id='9b2f4032-d106-4df2-8d3b-8355d49b1dfa'
        leverage=1 liquidation=23491.5

        margin=2128
        entry_margin=2128

        open=False

        opening_fee=2
        closing_fee=0
        maintenance_margin=4

        pl=0
        price=46974
        quantity=1
        running=True
        side='buy'
        stoploss=0
        stoploss_trailing_distance=0
        sum_cash_in_margin=0
        sum_cash_in_pl=0
        sum_funding_fees=0
        takeprofit=0
        type='market'
        client_id=None
        instrument='inverse_perp'
        pair='btc_usd'
        entry_notional_usd=1
        exit_notional_usd=None
        entry_btc_price=46974
        sum_quanto_adjustment_fees=0
        label=None
        """

        with tracer.start_as_current_span("clients.lnmarkets.open_purchase_order"):

            auth = APIAuthContext(key=params.credentials.api_key, secret=params.credentials.secret_key, passphrase=params.credentials.passphrase)
            config = APIClientConfig(authentication=auth, network=self._config.network, timeout=LNMConstants.HTTP_TIMEOUT_SECONDS)

            async with SDKLNMClient(config) as client:

                order = await client.perp.isolated.new_trade(
                    PerpOrder(
                        quantity=params.configuration.margin_usd,
                        leverage=params.configuration.leverage,
                        instrument="inverse_perp",
                        pair="btc_usd",
                        type="market",
                        side="buy"
                    )
                )

                print(order)

            open_order = OpenOrderDTO(
                order_id=str(order.id),
                entry_price=Decimal(order.entry_price or 0),
                balance_exposed=int(order.margin + order.maintenance_margin)
            )

            logger.info(
                "💵 Compra LN Markets executada",
                extra={
                    "user_id": params.user_id,
                    "position_id": open_order.order_id,
                    "price": str(open_order.entry_price),
                    "margin_used": str(open_order.balance_exposed),
                    "leverage": params.configuration.leverage,
                },
            )

            print(f"💵 Nova compra LN Markets realizada | Preço: {open_order.entry_price}")
            print(f"COMPARANDO PRICE: {order.price} | ENTRY PRICE: {order.entry_price}")
            return open_order


    async def close_profitable_order(self, user_id: UUID, credentials: CredentialsDTO, position_id: str) -> ClosedOrderDTO:
        """
        EXEMPLO:
        canceled=False
        closed=True
        closed_at='2026-12-23T15:00:32.276Z'
        created_at='2026-12-23T14:34:15.637Z'
        entry_margin=2156
        entry_price=46368.5
        exit_price=46703
        filled_at='2026-12-23T14:34:15.637Z'
        id='e4242b05-2fff-4d5e-8980-37e1662d3349'
        leverage=1
        liquidation=23187.5
        margin=2156
        open=False

        opening_fee=2
        closing_fee=2
        maintenance_margin=2

        pl=15
        price=46368.5
        quantity=1
        running=False
        side='buy'
        stoploss=0
        stoploss_trailing_distance=0
        sum_cash_in_margin=0
        sum_cash_in_pl=0
        sum_funding_fees=0
        takeprofit=0
        type='market'
        client_id=None
        instrument='inverse_perp'
        pair='btc_usd'
        entry_notional_usd=1
        exit_notional_usd=1
        entry_btc_price=46368.5
        sum_quanto_adjustment_fees=0
        label=None
        """

        with tracer.start_as_current_span("clients.lnmarkets.close_profitable_order"):

            auth = APIAuthContext(key=credentials.api_key, secret=credentials.secret_key, passphrase=credentials.passphrase)
            config = APIClientConfig(authentication=auth, network=self._config.network, timeout=LNMConstants.HTTP_TIMEOUT_SECONDS)

            async with SDKLNMClient(config) as client:
                closed = await client.perp.isolated.close(PerpTradeParams(id=position_id, instrument="inverse_perp", pair="btc_usd"))

            closed_order = ClosedOrderDTO(
                user_id=user_id,
                order_id=position_id,
                profit=int(closed.pl - closed.opening_fee - closed.opening_fee),
                balance_exposed=int(closed.margin + closed.maintenance_margin),
                fees=int(closed.opening_fee + closed.closing_fee),
                exit_price=Decimal(str(closed.exit_price)),
                closed_at=datetime.fromisoformat(closed.closed_at.replace("Z", "+00:00")),
            )

            logger.info("💰 Venda LN Markets registrada",
                extra={
                    "user_id": user_id,
                    "position_id": closed_order.order_id,
                    "exit_price": str(closed_order.exit_price),
                    "pl": str(closed_order.profit),
                },
            )

            print(f"💰 Venda LN Markets :::::::::::::::::::::::::::::::::::::::::::::::::::::::::::: | Preço: {closed_order.exit_price}")
            return closed_order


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

        stream.on(LNMConstants.TICKER_TOPIC, on_ticker)

        await stream.connect()
        await stream.subscription.subscribe(
            SubscribeParams(topics=[LNMConstants.TICKER_TOPIC])
        )

        try:
            while True:
                price = await queue.get()
                print(f"💹 LNM: {price}")
                yield price
        finally:
            await stream.close()
