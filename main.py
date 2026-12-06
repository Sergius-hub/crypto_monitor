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


async def main() -> None:
    # Получаем настройки (pydantic_settings)
    settings = get_settings()
    setup_logging(settings.log_level)
    print( settings.log_level )

    logger.info("# 1 Создаем объект типа PriceMonitor")
    # 1 Создаем объект типа PriceMonitor
    monitor = PriceMonitor(settings)

    # Возвращает текущий запущенный цикл событий (event loop), внутри async функции (async def main())
    loop = asyncio.get_running_loop()
    # Регистрируем два сигнала 'CTRL+C' и kill <pid>, связываем их с monitor.stop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler( sig, monitor.stop )
        except NotImplementedError:
            pass
    logger.info("# 5 Цикл событий получен, регистрация сигналов 'SIGINT', 'SIGTERM' завершена.")

    try:
        # Запускаем оркестратор: регрессия, детекция, дедупликация, персистентность.
        await monitor.run()
    except asyncio.CancelledError:
        pass
    finally:
        logging.info("Monitor stopped.")


if __name__ == "__main__":
    asyncio.run(main())