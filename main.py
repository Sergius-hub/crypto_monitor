"""Точка входа."""
import asyncio
import logging
import signal

from src.config import get_settings
from src.analysis.monitor import PriceMonitor
from src.data.stream import PriceUpdate
from src.utils.logger import setup_logging

from src.analysis.monitor import BinancePriceStream
logger = logging.getLogger(__name__)

async def on_price_update(self, update: PriceUpdate) -> None:
    if update.symbol == self._settings.eth_symbol:
        self._last_eth = update.price
    elif update.symbol == self._settings.btc_symbol:
        self._last_btc = update.price
    if self._last_eth is None or self._last_btc is None:
        return

async def main() -> None:
    settings = get_settings()
    setup_logging(settings.log_level)

    # stream_1 = BinancePriceStream(
    #     symbols=[settings.eth_symbol, settings.btc_symbol],
    #     ws_url=settings.binance_ws_url,
    #     on_price=on_price_update,
    # )

    monitor = PriceMonitor(settings)

    # Возвращает текущий запущенный цикл событий (event loop), внутри async функции
    # loop = asyncio.get_running_loop()
    # Регистрируем два сигнала 'CTRL+C' и kill <pid>, связывем их с monitor.stop()
    # for sig in (signal.SIGINT, signal.SIGTERM):
    #     loop.add_signal_handler(sig, monitor.stop)

    # try:
        # Запускаем оркестратор: регрессия, детекция, дедупликация, персистентность.
        # await monitor.run()
    # except asyncio.CancelledError:
    #     pass
    # finally:
    #     logging.info("Monitor stopped.")


if __name__ == "__main__":
    asyncio.run(main())