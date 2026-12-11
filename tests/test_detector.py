"""Тесты IndependentMovementDetector: только создание объекта."""
import pytest

from src.analysis.detector import (
    IndependentMovementDetector,
    PriceSnapshot,
    DetectionResult,
)


class TestDetectorCreation:
    """Тесты создания объекта IndependentMovementDetector."""

    def test_create_with_defaults(self):
        """Объект создаётся с дефолтными параметрами."""
        det = IndependentMovementDetector()
        assert det is not None
        assert det.buffer_size == 0
        assert det.count_snap == 0
        assert det.count_ts == 0

    def test_create_with_custom_params(self):
        """Объект создаётся с кастомными параметрами."""
        det = IndependentMovementDetector(
            window_minutes=30,
            alert_threshold_percent=0.5,
            max_points=500,
        )
        assert det is not None
        assert det.buffer_size == 0

    def test_default_window_seconds(self):
        """Дефолтное окно — 60 минут = 3600 секунд."""
        det = IndependentMovementDetector()
        assert det._window_seconds == 3600

    def test_custom_window_seconds(self):
        """Кастомное окно пересчитывается в секунды."""
        det = IndependentMovementDetector(window_minutes=15)
        assert det._window_seconds == 15 * 60

    def test_default_beta_is_one(self):
        """Дефолтная β = 1.0 (ETH = BTC)."""
        det = IndependentMovementDetector()
        assert det.beta == 1.0

    def test_default_thresholds(self):
        """Дефолтные пороги: base=1.0, adaptive=1.0."""
        det = IndependentMovementDetector()
        assert det._base_threshold == 1.0
        assert det._adaptive_threshold == 1.0

    def test_custom_thresholds(self):
        """Кастомный порог применяется к base и adaptive."""
        det = IndependentMovementDetector(alert_threshold_percent=0.5)
        assert det._base_threshold == 0.5
        assert det._adaptive_threshold == 0.5

    def test_history_is_empty_on_creation(self):
        """Обе очереди пусты сразу после создания."""
        det = IndependentMovementDetector()
        assert len(det._timestamps) == 0
        assert len(det._snapshots) == 0

    def test_deque_maxlen_respected(self):
        """deque создаются с переданным maxlen."""
        det = IndependentMovementDetector(max_points=42)
        assert det._timestamps.maxlen == 42
        assert det._snapshots.maxlen == 42

    def test_default_maxlen(self):
        """Дефолтный maxlen = 100_000 для обеих очередей."""
        det = IndependentMovementDetector()
        assert det._timestamps.maxlen == 100_000
        assert det._snapshots.maxlen == 100_000

    def test_two_instances_are_independent(self):
        """Два объекта не разделяют состояние."""
        a = IndependentMovementDetector()
        b = IndependentMovementDetector()
        assert a._snapshots is not b._snapshots
        assert a._timestamps is not b._timestamps

    def test_beta_property_returns_float(self):
        """property beta возвращает float."""
        det = IndependentMovementDetector()
        assert isinstance(det.beta, float)

    def test_buffer_size_property(self):
        """property buffer_size возвращает 0 при создании."""
        det = IndependentMovementDetector()
        assert det.buffer_size == 0
        assert isinstance(det.buffer_size, int)

    def test_count_snap_and_count_ts_synced(self):
        """count_snap и count_ts равны 0 при создании."""
        det = IndependentMovementDetector()
        assert det.count_snap == det.count_ts == 0

    def test_create_with_zero_window(self):
        """window_minutes=0 — объект создаётся (валидации нет)."""
        det = IndependentMovementDetector(window_minutes=0)
        assert det._window_seconds == 0

    def test_create_with_negative_window(self):
        """Отрицательное окно — объект создаётся (валидации нет)."""
        det = IndependentMovementDetector(window_minutes=-5)
        assert det._window_seconds == -300

    def test_create_with_zero_max_points(self):
        """max_points=0 — deque(maxlen=0) создаётся, но не хранит элементы."""
        det = IndependentMovementDetector(max_points=0)
        assert det._snapshots.maxlen == 0
        assert det._timestamps.maxlen == 0
        assert det.buffer_size == 0

    def test_pricesnapshot_is_dataclass(self):
        """PriceSnapshot — dataclass с ожидаемыми полями."""
        from datetime import datetime, timezone
        snap = PriceSnapshot(
            timestamp=datetime.now(timezone.utc),
            eth_price=3400.0,
            btc_price=96000.0,
            eth_log=8.13,
            btc_log=11.47,
        )
        assert snap.eth_price == 3400.0
        assert snap.btc_price == 96000.0

    def test_detectionresult_is_dataclass(self):
        """DetectionResult — dataclass с ожидаемыми полями."""
        from datetime import datetime, timezone
        res = DetectionResult(
            timestamp=datetime.now(timezone.utc),
            eth_price=3400.0,
            btc_price=96000.0,
            start_eth_price=3390.0,
            start_btc_price=95900.0,
            raw_eth_change_percent=0.3,
            raw_btc_change_percent=0.1,
            btc_contribution_percent=0.1,
            independent_change_percent=0.2,
            beta_used=1.0,
            threshold_used=1.0,
            is_alert=False,
            direction="up",
        )
        assert res.is_alert is False
        assert res.direction == "up"