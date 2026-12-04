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
    symbol: str
    price: float
    timestamp: datetime


class BinancePriceStream:
    """Асинхронный клиент с авто-реконнектом."""

    def __init__(
        self,
        symbols: list[str],
        ws_url: str,
        on_price: Callable[[PriceUpdate], Awaitable[None]] | None = None,
    ):
        self._symbols = [s.lower() for s in symbols]
        self._ws_url = ws_url.rstrip("/")
        self._on_price = on_price
        self._running = False
        self._reconnect_delay = 1.0

    def _get_stream_url(self) -> str:
        """Возвращает строку stream"""
        streams = [f"{s}@markPrice@1s" for s in self._symbols]
        return f"{self._ws_url}/" + "/".join(streams)

    async def start(self) -> None:
        self._running = True
        url = self._get_stream_url()
        logger.info("Connecting to: %s", url)

        while self._running:
            try:
                await self._listen(url)
                self._reconnect_delay = 1.0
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
                self._reconnect_delay = min(self._reconnect_delay * 2, 60.0)

    async def _listen(self, url: str) -> None:
        async with websockets.connect(
            url, ping_interval=20, ping_timeout=10, close_timeout=5
        ) as ws:
            logger.info("✓ Connected to Binance Futures")
            async for message in ws:
                if not self._running:
                    break
                try:
                    data = json.loads(message)
                    await self._handle_message(data)
                except json.JSONDecodeError:
                    logger.warning("Invalid JSON: %s", str(message)[:100])

    async def _handle_message(self, data: dict) -> None:
        """Корректный парсинг combined stream (data — dict, не list)."""
        item = data.get("data")
        if not isinstance(item, dict):
            return
        if item.get("e") != "markPriceUpdate":
            return
        update = PriceUpdate(
            symbol=item["s"].lower(),
            price=float(item["p"]),
            timestamp=datetime.now(timezone.utc),
        )
        if self._on_price:
            await self._on_price(update)

    def stop(self) -> None:
        self._running = False