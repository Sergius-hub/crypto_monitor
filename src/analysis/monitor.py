"""Оркестратор: регрессия, детекция, дедупликация, персистентность."""
import logging
import math

from src.config import Settings
from src.data.database import (
    AlertRepository, BetaRepository, DatabaseManager, SymbolRepository,
)
from src.data.stream import BinancePriceStream, PriceUpdate
from src.analysis.regression import IncrementalRegression, RegressionResult
from src.analysis.detector import (
    IndependentMovementDetector, DetectionResult,
)
from src.analysis.atr import AdaptiveThreshold

logger = logging.getLogger(__name__)

# Регрессия обновляется раз в минуту: окно 7 дней = 10080 минутных точек
# _REGRESSION_TICK_SECONDS = 60

class PriceMonitor:

    def __init__(self, settings: Settings):

        self._settings = settings

        # self._regression = IncrementalRegression(
        #     window_size=settings.regression_window_points
        # )
        #
        # self._detector = IndependentMovementDetector(
        #     window_minutes=settings.detection_window_minutes,
        #     alert_threshold_percent=settings.alert_threshold_percent,
        # )
        # self._threshold_calc = AdaptiveThreshold(
        #     min_threshold_percent=settings.alert_threshold_percent,
        #     sigma_multiplier=settings.adaptive_threshold_sigma,
        # )
        #
        self._last_eth: float | None = None
        self._last_btc: float | None = None
        # self._prev_minute_eth: float | None = None
        # self._prev_minute_btc: float | None = None
        # self._last_regression_ts: float = 0.0
        # self._last_beta_update_ts: float = 0.0
        # self._last_alert_ts: float = 0.0

        logger.info( "# 2 Инициализируем атрибут экземпляра объекта класса PriceMonitor - _stream, объектом типа BinancePriceStream" )
        # 2 Инициализируем атрибут экземпляра объекта класса PriceMonitor - _stream,
        # объектом типа BinancePriceStream, устанавливаем ф-ю обратного вызова в качестве обработчика ()
        self._stream = BinancePriceStream(
            symbols=[settings.eth_symbol, settings.btc_symbol],
            ws_url=settings.binance_ws_url,
            on_price=self._on_price_update,
        )

        self._db: DatabaseManager | None = None
        # self._alert_repo: AlertRepository | None = None
        # self._beta_repo: BetaRepository | None = None
        # self._symbol_repo: SymbolRepository | None = None
        # self._eth_symbol_id: int | None = None
        # self._btc_symbol_id: int | None = None
        logger.info( "# 4 Инициализация объектов завершена." )

    async def _setup_database(self) -> None:
        """Устанавливаем настройки базы данных."""
        # База данных подключена
        if not self._settings.enable_database:
            return
        logger.info( "# 6 Подключаемся к базе данных" )
        # try:
        #     self._db = DatabaseManager(self._settings.database_url)
        #     await self._db.connect()
        #     self._symbol_repo = SymbolRepository(self._db)
        #     self._alert_repo = AlertRepository(self._db)
        #     self._beta_repo = BetaRepository(self._db)
        #     self._eth_symbol_id = await self._symbol_repo.get_or_create(
        #         self._settings.eth_symbol
        #     )
        #     self._btc_symbol_id = await self._symbol_repo.get_or_create(
        #         self._settings.btc_symbol
        #     )
        #     logger.info("Database connected")
        # except Exception as exc:
        #     logger.warning("DB unavailable, continuing without: %s", exc)
        #     self._db = None

    async def _on_price_update(self, update: PriceUpdate) -> None:
        """Обновляем цену если update.symbol соответствует символу в settings,
        пересчитываем результаты."""
        if update.symbol == self._settings.eth_symbol:
            self._last_eth = update.price
        elif update.symbol == self._settings.btc_symbol:
            self._last_btc = update.price
        if self._last_eth is None or self._last_btc is None:
            return

        # logger.info("# 8 Обновление цен завершено.")
        logger.info(f"Symbol: %s, price: %.2f", update.symbol.upper(), update.price)


        # ts = update.timestamp.timestamp()
        # self._detector.add_snapshot(
        #     update.timestamp, self._last_eth, self._last_btc
        # )
        #
        # # Минутный такт: лог-доходности → регрессия; наблюдение → адаптивный порог
        # if ts - self._last_regression_ts >= _REGRESSION_TICK_SECONDS:
        #     if (
        #         self._prev_minute_eth is not None
        #         and self._prev_minute_btc is not None
        #     ):
        #         r_eth = math.log(self._last_eth / self._prev_minute_eth)
        #         r_btc = math.log(self._last_btc / self._prev_minute_btc)
        #         self._regression.add(r_btc, r_eth)
        #     self._prev_minute_eth = self._last_eth
        #     self._prev_minute_btc = self._last_btc
        #     self._last_regression_ts = ts
        #
        #     thr = self._threshold_calc.calculate()
        #     self._detector.set_adaptive_threshold(thr.threshold)
        #     obs = self._detector.check_movement(update.timestamp)
        #     if obs is not None:
        #         self._threshold_calc.add_observation(
        #             obs.independent_change_percent
        #         )
        #
        # # Пересчёт β раз в час
        # if (
        #     ts - self._last_beta_update_ts
        #     >= self._settings.beta_update_interval_seconds
        # ):
        #     fit = self._regression.fit(self._settings.min_samples_for_beta)
        #     if fit.is_valid:
        #         self._detector.set_beta(fit.beta)
        #         logger.info(
        #             "Beta updated: %.4f (R2=%.3f, n=%d)",
        #             fit.beta, fit.r_squared, fit.n_samples,
        #         )
        #         await self._save_beta(fit)
        #     self._last_beta_update_ts = ts
        #
        # # Детекция + дедупликация по cooldown
        # result = self._detector.check_movement(update.timestamp)
        # if result is None or not result.is_alert:
        #     return
        # if ts - self._last_alert_ts < self._settings.alert_cooldown_seconds:
        #     return
        # self._last_alert_ts = ts
        # logger.warning(result.format_alert())
        # await self._save_alert(result)

    # async def _save_beta(self, fit: RegressionResult) -> None:
    #     if not (
    #         self._beta_repo
    #         and self._eth_symbol_id
    #         and self._btc_symbol_id
    #     ):
    #         return
    #     try:
    #         await self._beta_repo.save_estimate(
    #             base_id=self._eth_symbol_id,
    #             ref_id=self._btc_symbol_id,
    #             beta=fit.beta,
    #             alpha=fit.alpha,
    #             r_squared=fit.r_squared,
    #             n_samples=fit.n_samples,
    #             window_days=self._settings.regression_window_days,
    #         )
    #     except Exception as exc:
    #         logger.warning("Beta save failed: %s", exc)
    #
    # async def _save_alert(self, result: DetectionResult) -> None:
    #     if not (self._alert_repo and self._eth_symbol_id):
    #         return
    #     try:
    #         await self._alert_repo.save_alert(
    #             symbol_id=self._eth_symbol_id,
    #             independent_change=result.independent_change_percent,
    #             raw_eth_change=result.raw_eth_change_percent,
    #             raw_btc_change=result.raw_btc_change_percent,
    #             beta_used=result.beta_used,
    #             direction=result.direction,
    #             threshold_used=result.threshold_used,
    #         )
    #     except Exception as exc:
    #         logger.warning("Alert save failed: %s", exc)

    async def run(self) -> None:

        await self._setup_database()
        try:
            logger.info( "# 7 Запускаем соединенние " )
            await self._stream.start()
        finally:
            if self._db:
                await self._db.disconnect()

    def stop(self) -> None:
        self._stream.stop()