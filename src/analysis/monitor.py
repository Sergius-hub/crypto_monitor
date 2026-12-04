"""Оркестратор — заполняет регрессию, дедуплицирует алерты, шлёт в БД."""
import logging
import math
from datetime import datetime

from src.config import Settings
from src.data.database import (
    AlertRepository, BetaRepository, DatabaseManager, SymbolRepository,
)
from src.data.stream import BinancePriceStream, PriceUpdate
from src.analysis.regression import IncrementalRegression
from src.analysis.detector import IndependentMovementDetector
from src.analysis.atr import AdaptiveThreshold

logger = logging.getLogger(__name__)

# Регрессия обновляется раз в минуту, чтобы окно 7 дней = 10080 минутных точек
_REGRESSION_TICK_SECONDS = 60


class PriceMonitor:
    def __init__(self, settings: Settings):
        self._settings = settings

        self._regression = IncrementalRegression(
            window_size=settings.regression_window_points
        )
        self._detector = IndependentMovementDetector(
            window_minutes=settings.detection_window_minutes,
            alert_threshold_percent=settings.alert_threshold_percent,
        )
        self._threshold_calc = AdaptiveThreshold(
            min_threshold_percent=settings.alert_threshold_percent,
            sigma_multiplier=settings.adaptive_threshold_sigma,
        )

        self._last_eth: float | None = None
        self._last_btc: float | None = None
        self._prev_minute_eth: float | None = None
        self._prev_minute_btc: float | None = None
        self._last_regression_ts: float = 0.0
        self._last_beta_update_ts: float = 0.0
        self._last_alert_ts: float = 0.0

        self._stream = BinancePriceStream(
            symbols=[settings.eth_symbol, settings.btc_symbol],
            ws_url=settings.binance_ws_url,
            on_price=self._on_price_update,
        )

        self._db: DatabaseManager | None = None
        self._alert_repo: AlertRepository | None = None
        self._beta_repo: BetaRepository | None = None
        self._symbol_repo: SymbolRepository | None = None
        self._eth_symbol_id: int | None = None

    async def _setup_database(self) -> None:
        if not self._settings.enable_database:
            return
        try:
            self._db = DatabaseManager(self._settings.database_url)
            await self._db.connect()
            self._symbol_repo = SymbolRepository(self._db)
            self._alert_repo = AlertRepository(self._db)
            self._beta_repo = BetaRepository(self._db)
            self._eth_symbol_id = await self._symbol_repo.get_or_create(
                self._settings.eth_symbol
            )
            logger.info("Database connected")
        except Exception as exc:
            logger.warning("DB unavailable, continuing without: %s", exc)
            self._db = None

    async def _on_price_update(self, update: PriceUpdate) -> None:
        if update.symbol == self._settings.eth_symbol:
            self._last_eth = update.price
        elif update.symbol == self._settings.btc_symbol:
            self._last_btc = update.price
        if self._last_eth is None or self._last_btc is None:
            return