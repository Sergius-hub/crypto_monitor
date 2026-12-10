import logging
import math
from bisect import bisect_right
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)

@dataclass
class PriceSnapshot:
    timestamp: datetime
    eth_price: float
    btc_price: float
    eth_log: float
    btc_log: float


@dataclass
class DetectionResult:
    """Детектор собственных движений — O(log n) через бинарный поиск."""
    timestamp: datetime
    eth_price: float
    btc_price: float
    start_eth_price: float
    start_btc_price: float
    raw_eth_change_percent: float
    raw_btc_change_percent: float
    btc_contribution_percent: float
    independent_change_percent: float
    beta_used: float
    threshold_used: float
    is_alert: bool
    direction: str

    def format_alert(self) -> str:
        arrow = "📈" if self.direction == "up" else "📉"
        return (
            f"\n{'=' * 60}\n"
            f"{arrow} ALERT: Independent ETH movement detected!\n"
            f"{'=' * 60}\n"
            f"  Time:              {self.timestamp:%Y-%m-%d %H:%M:%S}\n"
            f"  Independent move:  {self.independent_change_percent:+.2f}% "
            f"(threshold: {self.threshold_used:.2f}%)\n"
            f"  ETH: {self.start_eth_price:.2f} → {self.eth_price:.2f} "
            f"(raw: {self.raw_eth_change_percent:+.2f}%)\n"
            f"  BTC: {self.start_btc_price:.2f} → {self.btc_price:.2f} "
            f"(raw: {self.raw_btc_change_percent:+.2f}%)\n"
            f"  Beta used:         {self.beta_used:.4f}\n"
            f"  BTC contribution:  {self.btc_contribution_percent:+.2f}%\n"
            f"{'=' * 60}"
        )


class IndependentMovementDetector:
    """Синхронизированные deque по времени и snapshot."""

    def __init__(
        self,
        window_minutes: int = 60,
        alert_threshold_percent: float = 1.0,
        max_points: int = 100_000,
    ):
        self._window_seconds = window_minutes * 60
        self._base_threshold = alert_threshold_percent
        self._beta = 1.0
        self._adaptive_threshold = alert_threshold_percent
        # Очередь таймштампов времени
        self._timestamps: deque[float] = deque(maxlen=max_points)
        # Очередь снэпшотов
        self._snapshots: deque[PriceSnapshot] = deque(maxlen=max_points)

    def set_beta(self, beta: float) -> None:
        self._beta = beta

    def set_adaptive_threshold(self, threshold: float) -> None:
        # Устанавливаем процент адаптивного порога в детектор, выбираем больше базового (1.0)
        self._adaptive_threshold = max(threshold, self._base_threshold)

    def add_snapshot(
            self,
            timestamp: datetime,
            eth_price: float,
            btc_price: float
    ) -> None:
        """Добавляем цены в очередь '_snapshots' и штамп времени в '_timestamps'"""
        if eth_price <= 0 or btc_price <= 0:
            logger.warning("Invalid price: eth=%s, btc=%s", eth_price, btc_price)
            return
        self._snapshots.append(PriceSnapshot(
            timestamp=timestamp,
            eth_price=eth_price,
            btc_price=btc_price,
            eth_log=math.log(eth_price),
            btc_log=math.log(btc_price),
        ))
        self._timestamps.append(timestamp.timestamp())

    def _snapshot_at_or_before(self, target_ts: float) -> PriceSnapshot | None:
        """Получить через бинарный поиск снапшот по времени target_ts (в deque нет индексов)."""
        if not self._timestamps:
            return None
        idx = bisect_right(self._timestamps, target_ts)
        if idx == 0:
            return None
        return self._snapshots[idx - 1]

    def check_movement(
        self,
        current_time: datetime,
        threshold_percent: float | None = None
    ) -> DetectionResult | None:
        """Проверяем движение, поднимаем Alert, возвращаем результат Детекции (DetectionResult)."""
        if len(self._snapshots) < 2:
            return None
        # Определяем последний PriceSnapshot
        current = self._snapshots[-1]
        # Начало 60-минутного окна (получить время = текущее - self._window_seconds)
        window_start_ts = (
            current_time - timedelta(seconds=self._window_seconds)
        ).timestamp()
        # Получить PriceSnapshot через Бинарный поиск (до или после)
        start = self._snapshot_at_or_before(window_start_ts)
        if start is None or start is current:
            # Если снапшот не найден, присваиваем крайний слева из очереди
            start = self._snapshots[0]

        if start.timestamp >= current.timestamp:
            return None

        # Вычисляем разницу по Формуле собственного движения
        # indep_log = ln(P_eth) − β·ln(P_btc)
        eth_log_change = current.eth_log - start.eth_log
        btc_log_change = current.btc_log - start.btc_log
        indep_log = eth_log_change - self._beta * btc_log_change

        raw_eth = (math.exp(eth_log_change) - 1) * 100
        raw_btc = (math.exp(btc_log_change) - 1) * 100
        btc_contrib = (math.exp(self._beta * btc_log_change) - 1) * 100
        # Вычисляем процент движения (избавляемся от логарифма)
        indep = (math.exp(indep_log) - 1) * 100

        # Процент адаптивного порога или база 1.0
        threshold = (
            threshold_percent
            if threshold_percent is not None
            else self._adaptive_threshold
        )
        # Поднимаем Alert если движение превышает процент
        is_alert = abs(indep) >= threshold

        # print(f"DETECTOR: indep:{indep:.3f}%, thr: {threshold}, |indep| >= thr: {is_alert}\n")

        # Возврат результата детекции
        return DetectionResult(
            timestamp=current_time,
            eth_price=current.eth_price,
            btc_price=current.btc_price,
            start_eth_price=start.eth_price,
            start_btc_price=start.btc_price,
            raw_eth_change_percent=raw_eth,
            raw_btc_change_percent=raw_btc,
            btc_contribution_percent=btc_contrib,
            independent_change_percent=indep,
            beta_used=self._beta,
            threshold_used=threshold,
            is_alert=is_alert,
            direction="up" if indep > 0 else "down",
        )

    def snapshot_view(self):
        pass

    @property
    def beta(self) -> float:
        return self._beta

    @property
    def buffer_size(self) -> int:
        return len(self._snapshots)

    @property
    def count_snap(self) -> int:
        return len(self._snapshots)

    @property
    def count_ts( self ) -> int:
        return len( self._timestamps )
