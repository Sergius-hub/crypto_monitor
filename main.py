"""Точка входа."""
import asyncio
import logging
import signal

from src.config import get_settings
from src.analysis.monitor import PriceMonitor
from src.utils.logger import setup_logging


async def main() -> None:
    settings = get_settings()
    setup_logging(settings.log_level)

    monitor = PriceMonitor(settings)

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, monitor.stop)

    try:
        await monitor.run()
    except asyncio.CancelledError:
        pass
    finally:
        logging.info("Monitor stopped.")


if __name__ == "__main__":
    asyncio.run(main())