"""Точка входа."""
import asyncio
import logging
import signal

from src.config import get_settings
from src.analysis.regression import IncrementalRegression
from src.analysis.detector import IndependentMovementDetector
from src.analysis.atr import AdaptiveThreshold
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

    # Создаем объект регрессии
    regression = IncrementalRegression(
        window_size=settings.regression_window_points
    )

    # Создаем объект Детектора
    detector = IndependentMovementDetector(
        window_minutes=settings.detection_window_minutes,
        alert_threshold_percent=settings.alert_threshold_percent,
    )

    # Создаем объект AdaptiveThreshold
    threshold_calc = AdaptiveThreshold(
        min_threshold_percent=settings.alert_threshold_percent,
        sigma_multiplier=settings.adaptive_threshold_sigma,
    )

    logger.info("# 1 Создаем поток")
    # Создаем поток
    stream = BinancePriceStream(
        symbols=[settings.eth_symbol, settings.btc_symbol],
        ws_url=settings.binance_ws_url,
    )

    logger.info("# 3 Создаем монитор")
    # Создаем объект типа PriceMonitor
    monitor = PriceMonitor(settings, stream, regression, detector, threshold_calc)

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