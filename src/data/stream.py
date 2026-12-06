"""WebSocket клиент Binance Futures."""
import asyncio
import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Awaitable, Callable

import websockets

logger = logging.getLogger(__name__)


@dataclass
class PriceUpdate:
    """Хранит: символ, цену, на момент времени."""
    symbol: str
    price: float
    timestamp: datetime


class BinancePriceStream:
    """Асинхронный клиент с авто-реконнектом."""

    def __init__(
        self,
        symbols: list[str],
        ws_url: str,
        on_price: Callable[[PriceUpdate], Awaitable[None]] | None = None, # Callable[[P1, P2, ...], R] , где P1, P2, .... - позиционные параметры, R - тип возвращаемого значения
    ):
        logger.info(f"# 3 Инициализация атрибутов экземпляра объекта класса BinancePriceStream")
        # 3 Инициализация атрибутов экземпляра объекта класса BinancePriceStream
        self._symbols = [s.lower() for s in symbols]
        self._ws_url = ws_url.rstrip("/")
        self._on_price = on_price
        self._running = False
        self._reconnect_delay = 1.0

    def _get_stream_url(self) -> str:
        """Возвращает строку stream"""
        streams = [f"{s}@markPrice@1s" for s in self._symbols]
        return f"{self._ws_url}" + "/".join(streams)

    def _subscribe_payload( self ) -> dict:
        """JSON-запрос подписки на стримы."""
        return {
            "method": "SUBSCRIBE",
            "params": [f"{s}@markPrice@1s" for s in self._symbols],
            "id": 1,
        }

    def _unsubscribe_payload( self ) -> dict:
        """JSON-запрос подписки на стримы."""
        return {
            "method": "UNSUBSCRIBE",
            "params": [f"{s}@markPrice@1s" for s in self._symbols],
            "id": 2,
        }

    async def start(self) -> None:
        """Соединяемся с Binance Stream, получаем данные, парсим."""
        self._running = True
        url = self._get_stream_url()
        logger.info("Connecting to: %s", url)

        while self._running:
            try:
                await self._listen(url)
                self._reconnect_delay = 1.0
                await asyncio.sleep( self._reconnect_delay )
            except asyncio.CancelledError:
                break
            except Exception as exc:
                if not self._running:
                    break
                logger.warning(
                    "Connection lost: %s. Reconnect in %.1fs",
                    exc, self._reconnect_delay,
                )
                await asyncio.sleep(self._reconnect_delay)
                self._reconnect_delay = min(self._reconnect_delay * 2, 16.0)
                if self._reconnect_delay > 16.0:
                    self.stop()

    async def _listen(self, url: str) -> None:
        async with websockets.connect(
            url, ping_interval=20, ping_timeout=10, close_timeout=5
        ) as ws:
            logger.info("✓ Connected to Binance Futures")

            # Динамическая подписка
            # await ws.send( json.dumps( self._subscribe_payload() ) )

            async for message in ws:
                if not self._running:
                    break
                logger.debug( "Raw frame: %s", message[:200] )
                try:
                    data = json.loads(message)                    
                    await self._handle_message(data)
                except json.JSONDecodeError:
                    logger.warning("Invalid JSON: %s", str(message)[:100])

    async def _handle_message(self, data: dict) -> None:
        """Парсинг combined stream, обновляем символы."""
        item = data.get("data")
        if not isinstance(item, dict):
            return
        if item.get("e") != "markPriceUpdate":
            return
        # Создаем целый объект типа PriceUpdate
        update = PriceUpdate(
            symbol=item["s"].lower(),
            price=float(item["p"]),
            timestamp=datetime.now(timezone.utc),
        )
        # Если имеется адрес функции обработчика выполняем функцию с аргументом объекта типа PriceUpdate
        if self._on_price:
            await self._on_price(update)

    def stop(self) -> None:
        # Динамическая отподписка
        # await ws.send( json.dumps( self._subscribe_payload() ) )
        self._running = False