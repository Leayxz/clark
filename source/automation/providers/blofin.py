import asyncio
import base64
import hashlib
import hmac
import json
import os
import time
import traceback
from collections.abc import AsyncIterator
from decimal import Decimal
from datetime import datetime, timezone
from urllib.parse import urlencode
from uuid import UUID, uuid4

import requests
import websockets
from websockets.exceptions import ConnectionClosed

from ...dtos import (
    ClosedOrderDTO,
    CredentialsDTO,
    FundingFee,
    FundingRate,
    OpenOrderDTO,
    PerpFill,
    PositionMode,
)
from ...telemetry.logging import logger
from ...telemetry.tracing import tracer

ROUNDTRIP_FEE_BTC = Decimal("0.0012")


class BlofinConstants:
    INST_ID = "BTC-USD"
    CONTRACT_VALUE = Decimal("1")
    MARGIN_MODE = "isolated"
    POSITION_SIDE = "long"
    PRODUCT_TYPE = "COIN-FUTURES"
    PERP_ERROR_POSITION_MODE_ALREADY_SET = "110019"
    BASE_URL = "https://openapi.blofin.com"
    WS_URL = "wss://openapi.blofin.com/ws/public"
    HEARTBEAT_SECONDS = 25
    HTTP_TIMEOUT_SECONDS = 30
    FILL_RETRIES = 5
    FILL_RETRY_SECONDS = 0.5


class BlofinAPIError(Exception):
    """Erro da API BloFin: code != "0" ou falha de transporte."""


class BlofinClient:
    """Client HTTP/WS do perp Coin-M BTC-USD da BloFin.

    A BloFin é custodial: os fundos ficam na exchange e cada chamada leva as credenciais do
    usuário (CredentialsDTO). A base HTTP vem de BLOFIN_BASE_URL e o WS de BLOFIN_WS_URL,
    o que permite apontar para a demo nos testes.
    """

    BASE_URL_ENV_VAR = "BLOFIN_BASE_URL"
    WS_URL_ENV_VAR = "BLOFIN_WS_URL"

    def __init__(self, *, base_url: str | None = None, ws_url: str | None = None) -> None:
        self._base_url = (base_url or os.environ.get(self.BASE_URL_ENV_VAR) or BlofinConstants.BASE_URL).rstrip("/")
        self._ws_url = ws_url or os.environ.get(self.WS_URL_ENV_VAR) or BlofinConstants.WS_URL

    async def subscribe_ticker(self) -> AsyncIterator[Decimal]:
        while True:
            try:
                async with websockets.connect(self._ws_url) as websocket:
                    await websocket.send(json.dumps({"op": "subscribe", "args": [{"channel": "tickers", "instId": BlofinConstants.INST_ID}]}))

                    while True:

                        try:
                            message = await asyncio.wait_for(websocket.recv(), timeout=BlofinConstants.HEARTBEAT_SECONDS)

                        except ConnectionClosed as error:
                            print(f"🔴 WebSocket BloFin fechado pelo servidor: {error} | Reconectando...")
                            logger.warning("WebSocket BloFin fechado pelo servidor: %s | Reconectando...", error)
                            break

                        except asyncio.TimeoutError:
                            await websocket.send("ping")

                            try:
                                message = await asyncio.wait_for(websocket.recv(), timeout=BlofinConstants.HEARTBEAT_SECONDS)

                            except asyncio.TimeoutError:
                                raise BlofinAPIError("BloFin WS não respondeu 'pong' ao heartbeat.")

                        if message == "pong":
                            continue

                        ticker = json.loads(message).get("data") or []
                        current_price = ticker[0].get("last") if ticker else None
                        if current_price is None:
                            continue

                        print(f"🟢 BloFin perp: {current_price}")
                        yield Decimal(str(current_price))

            except Exception as error:
                print(f"Websocket Error: {error} | Tentando reconectar em 5 segundos...")
                traceback.print_exc()
                await asyncio.sleep(5)

    def _request(self, credentials: CredentialsDTO, method: str, path: str, params: dict | None = None, body: dict | None = None) -> dict:
        missing = [field for field in ("API_KEY", "API_SECRET") if not getattr(credentials, field)]
        if missing:
            raise BlofinAPIError(f"Credenciais BloFin incompletas: {', '.join(missing)}.")

        query = urlencode(params) if params else ""
        request_path = f"{path}?{query}" if query else path
        body_str = json.dumps(body) if body is not None else ""
        timestamp = str(int(time.time() * 1000))
        nonce = str(uuid4())

        prehash = f"{request_path}{method.upper()}{timestamp}{nonce}{body_str}"
        signature = base64.b64encode(hmac.new(credentials.API_SECRET.encode(), prehash.encode(), hashlib.sha256).hexdigest().encode()).decode()

        headers = {
            "Content-Type": "application/json",
            "ACCESS-KEY": credentials.API_KEY,
            "ACCESS-SIGN": signature,
            "ACCESS-TIMESTAMP": timestamp,
            "ACCESS-NONCE": nonce,
        }
        if credentials.API_PASSPHRASE:
            headers["ACCESS-PASSPHRASE"] = credentials.API_PASSPHRASE

        response = requests.request(
            method.upper(),
            f"{self._base_url}{request_path}",
            headers=headers,
            json=body,
            timeout=BlofinConstants.HTTP_TIMEOUT_SECONDS,
        )
        payload = response.json()

        if response.status_code != 200 or payload.get("code") != "0":
            print(f"[DEBUG BloFin] {method.upper()} {request_path} | status={response.status_code} | payload={payload}")
            raise BlofinAPIError(f"BloFin {method.upper()} {request_path} falhou: {payload.get('code')} - {payload.get('msg')}")

        return payload

    @staticmethod
    def _decimal(value) -> Decimal:
        return Decimal(str(value)) if value not in (None, "") else Decimal("0")

    async def set_position_mode(self, credentials: CredentialsDTO) -> dict:
        """Hedge mode com posições individuais (vision.md §5): cada operação é uma posição própria."""
        try:
            return await asyncio.to_thread(
                self._request, credentials, "POST", "/api/v1/account/set-position-mode",
                body={"positionMode": "long_short_mode", "multiPosition": "true"},
            )
        except BlofinAPIError as error:
            if BlofinConstants.PERP_ERROR_POSITION_MODE_ALREADY_SET not in str(error):
                raise
            return {}

    async def get_position_mode(self, credentials: CredentialsDTO) -> PositionMode:
        payload = await asyncio.to_thread(self._request, credentials, "GET", "/api/v1/account/position-mode")
        data = payload.get("data") or {}
        return PositionMode(position_mode=str(data.get("positionMode") or ""), multi_position=bool(data.get("multiPosition")))


    async def set_leverage(self, credentials: CredentialsDTO, leverage: int) -> dict:
        """Define a alavancagem do instrumento. O limite de 1x a 5x vem validado dos serializers."""
        return await asyncio.to_thread(
            self._request, credentials, "POST", "/api/v1/account/set-leverage",
            body={"instId": BlofinConstants.INST_ID, "marginMode": BlofinConstants.MARGIN_MODE, "leverage": str(leverage), "positionSide": BlofinConstants.POSITION_SIDE},
        )


    async def open_purchase_order(self, user_id: UUID, credentials: CredentialsDTO, quantity: Decimal | int,) -> OpenOrderDTO:
        """Compra market de `size` contratos; abre uma posição individual (multi-posição)."""

        with tracer.start_as_current_span("clients.blofin.open_purchase_order"):

            open_order = await asyncio.to_thread(
                self._request, credentials, "POST", "/api/v1/trade/order",
                body={
                    "instId": BlofinConstants.INST_ID,
                    "marginMode": BlofinConstants.MARGIN_MODE,
                    "positionSide": BlofinConstants.POSITION_SIDE,
                    "side": "buy",
                    "orderType": "market",
                    "size": str(quantity),
                },
            )

            order = (open_order.get("data") or [{}])[0]
            if str(order.get("code")) != "0":
                raise BlofinAPIError(f"BloFin rejeitou a compra de {BlofinConstants.INST_ID}: {order.get('code')} - {order.get('msg')}")

            order_id = str(order["orderId"])
            fill = await self._wait_fill(credentials, order_id=order_id, side="buy")

            position = OpenOrderDTO(
                order_id=fill.position_id,
                entry_price=fill.price,
                margin_used=(fill.size * BlofinConstants.CONTRACT_VALUE) / fill.price,
                opened_at=fill.filled_at_ms,
            )

            logger.info("💵 Compra BloFin perp executada",
                extra={
                    "user_id": user_id,
                    "inst_id": BlofinConstants.INST_ID,
                    "position_id": position.order_id,
                    "price": str(position.entry_price),
                    "margin_used": str(position.margin_used),
                    "opened_at": position.opened_at,
                },
            )

            print(f"💵 Nova compra realizada | Preço: {position.entry_price}")
            return position

    async def close_profitable_order(self, user_id: UUID, credentials: CredentialsDTO, position_id: str) -> ClosedOrderDTO:
        """Fecha somente a posição individual de `position_id` (vision.md §5)."""

        with tracer.start_as_current_span("clients.blofin.close_profitable_order"):
            close_started_ms = int(time.time() * 1000)
            closed = await asyncio.to_thread( self._request, credentials, "POST", "/api/v1/trade/close-position", body={"instId": BlofinConstants.INST_ID, "marginMode": BlofinConstants.MARGIN_MODE, "positionSide": BlofinConstants.POSITION_SIDE, "positionId": position_id}, )
            
            if str(closed.get("code")) not in ("0", ""):
                raise BlofinAPIError(f"BloFin rejeitou o fechamento da posição {position_id}: {closed.get('code')} - {closed.get('msg')}")

            fill = await self._wait_fill(credentials, position_id=position_id, side="sell", since_ms=close_started_ms)

            exit_fee = fill.fee_btc
            closed_order = ClosedOrderDTO(
                user_id=user_id,
                order_id=position_id,
                closed_at=datetime.fromtimestamp(fill.filled_at_ms / 1000, tz=timezone.utc),
                profit=fill.fill_pnl_btc - ROUNDTRIP_FEE_BTC,
                fees=ROUNDTRIP_FEE_BTC,
                exit_price=fill.price,
            )

            logger.info(
                "💰 Venda na BloFin perp registrada",
                extra={
                    "user_id": user_id,
                    "inst_id": BlofinConstants.INST_ID,
                    "position_id": closed_order.order_id,
                    "price": str(fill.price),
                    "exit_price": str(closed_order.exit_price),
                    "fill_pnl_btc": str(fill.fill_pnl_btc),
                    "profit": str(closed_order.profit),
                    "fees_btc": str(closed_order.fees),
                },
            )
            print(f"💰 Venda realizada | Preço: {closed_order.exit_price}")
            logger.info("💰 Venda realizada | Preço: %s", closed_order.exit_price)
            return closed_order

    async def get_open_positions(self, credentials: CredentialsDTO) -> list[OpenOrderDTO]:
        """
        Exemplo de retorno:
        [OpenOrderDTO(
            order_id='1000001142587',
            entry_price=Decimal('47679.900000000000000000'),
            margin_used=Decimal('0.000020973198349828'),
            opened_at=1797199916688),
        ]
        """

        payload = await asyncio.to_thread(self._request, credentials, "GET", "/api/v1/account/positions", params={"instId": BlofinConstants.INST_ID})

        positions: list[OpenOrderDTO] = []

        for item in payload.get("data") or []:
            size_signed = self._decimal(item.get("positions"))
            positions.append(OpenOrderDTO(
                order_id=str(item.get("positionId") or ""),
                entry_price=self._decimal(item.get("averagePrice")),
                margin_used=self._decimal(item.get("margin")),
                opened_at=int(self._decimal(item.get("createTime"))),
            ))

        return positions


    async def get_btc_balance(self, credentials: CredentialsDTO) -> tuple[Decimal, Decimal]:
        """
        Exemplo de Resposta:
        {'code': '0',
        'msg': 'success',
        'data': {'ts': '1797275711977', 'totalEquity': '466.56566621623463595', 'isolatedEquity': '5.861803132796753677', 'details': [{'currency': 'BTC', 'equity': '0.009997304425728784', 'balance': '0.009871701033439948', 'ts': '1797275711977', 'isolatedEquity': '0.000125603392288836', 'available': '0.009871701033439822', 'availableEquity': '0.009871701033439822', 'frozen': '0.000127118220342366', 'orderFrozen': '0.000000000000000126', 'equityUsd': '466.56566621623463595', 'isolatedUnrealizedPnl': '-0.000001514828053404', 'bonus': '0'}]}}
        """

        payload = await asyncio.to_thread(self._request, credentials, "GET", "/api/v1/account/balance", params={"productType": BlofinConstants.PRODUCT_TYPE})
        details = (payload.get("data") or {}).get("details") or []
        btc = next((detail for detail in details if detail.get("currency") == "BTC"), None)
        if btc is None:
            raise BlofinAPIError(f"BloFin não retornou saldo de BTC na conta {BlofinConstants.PRODUCT_TYPE}.")
        balance_available = self._decimal(btc.get("available"))
        total_balance = self._decimal(btc.get("equity"))
        logger.info("WALLET BUSCADA COM SUCESSO: available=%s equity=%s", balance_available, total_balance)
        return balance_available, total_balance


    async def get_funding_rate(self, credentials: CredentialsDTO) -> FundingRate:
        payload = await asyncio.to_thread(self._request, credentials, "GET", "/api/v1/market/funding-rate", params={"instId": BlofinConstants.INST_ID})
        data = payload.get("data") or []

        if not data:
            raise BlofinAPIError(f"BloFin não retornou o funding rate de {BlofinConstants.INST_ID}.")

        item = data[0]
        return FundingRate(rate=self._decimal(item.get("fundingRate")), funding_time_ms=int(self._decimal(item.get("fundingTime"))))

    async def get_funding_fees(self, credentials: CredentialsDTO, begin_ms: int, end_ms: int) -> list[FundingFee]:
        """Cobranças de funding (8h) por posição. A BloFin limita a janela a 7 dias."""
        payload = await asyncio.to_thread(
            self._request, credentials, "GET", "/api/v1/account/funding-fees",
            params={"instId": BlofinConstants.INST_ID, "begin": str(begin_ms), "end": str(end_ms), "limit": "100"},
        )

        return [
            FundingFee(
                bill_id=str(item.get("billId") or ""),
                position_id=str(item.get("positionId") or ""),
                funding_fee_btc=self._decimal(item.get("fundingFee")),
                funding_time_ms=int(self._decimal(item.get("fundingTime"))),
                position_size=self._decimal(item.get("positionSize")),
            )
            for item in payload.get("data") or []
        ]

    async def get_fills(self, credentials: CredentialsDTO, since_ms: int = 0) -> list[PerpFill]:
        payload = await asyncio.to_thread(
            self._request, credentials, "GET", "/api/v1/trade/fills-history",
            params={"instId": BlofinConstants.INST_ID, "begin": str(since_ms), "limit": "100"},
        )

        fills: list[PerpFill] = []
        for item in payload.get("data") or []:
            fills.append(PerpFill(
                order_id=str(item.get("orderId") or ""),
                side=str(item.get("side") or ""),
                price=self._decimal(item.get("fillPrice")),
                size=self._decimal(item.get("fillSize")),
                fee_btc=self._decimal(item.get("fee")),
                fill_pnl_btc=self._decimal(item.get("fillPnl")),
                position_id=str(item.get("positionId") or ""),
                filled_at_ms=int(self._decimal(item.get("ts"))),
            ))

        return fills

    async def _wait_fill(self, credentials: CredentialsDTO, side: str, order_id: str | None = None,
                         position_id: str | None = None, since_ms: int = 0) -> PerpFill:

        for _ in range(BlofinConstants.FILL_RETRIES):
            fills = await self.get_fills(credentials, since_ms=since_ms)
            candidates = [
                fill for fill in fills
                if fill.side == side
                and (order_id is None or fill.order_id == order_id)
                and (position_id is None or fill.position_id == position_id)
            ]
            if candidates:
                return max(candidates, key=lambda fill: fill.filled_at_ms)

            await asyncio.sleep(BlofinConstants.FILL_RETRY_SECONDS)

        raise BlofinAPIError(f"Fill de {side} não encontrado na BloFin (order_id={order_id}, position_id={position_id}).")
