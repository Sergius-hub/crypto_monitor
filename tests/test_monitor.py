"""Тесты PriceMonitor: только создание объекта."""
import pytest
from unittest.mock import MagicMock

from src.analysis.monitor import PriceMonitor


@pytest.fixture
def fake_settings():
    """Мок Settings с нужными полями."""
    s = MagicMock()
    s.eth_symbol = "ethusdt"
    s.btc_symbol = "btcusdt"
    s.enable_database = False
    s.database_url = "postgresql+asyncpg://x:y@localhost/db"
    s.regression_tick_seconds = 60
    s.beta_update_interval_seconds = 3600
    s.min_samples_for_beta = 1000
    s.alert_cooldown_seconds = 300
    s.regression_window_days = 7
    return s


@pytest.fixture
def fake_stream():
    return MagicMock()


@pytest.fixture
def fake_regression():
    return MagicMock()


@pytest.fixture
def fake_detector():
    return MagicMock()


@pytest.fixture
def fake_threshold():
    return MagicMock()


class TestPriceMonitorCreation:
    """Тесты создания объекта PriceMonitor."""

    def test_create_with_all_deps(
        self, fake_settings, fake_stream, fake_regression,
        fake_detector, fake_threshold,
    ):
        """Объект создаётся со всеми зависимостями."""
        monitor = PriceMonitor(
            settings=fake_settings,
            stream=fake_stream,
            regression=fake_regression,
            detector=fake_detector,
            threshold_calc=fake_threshold,
        )
        assert monitor is not None

    def test_dependencies_stored(
        self, fake_settings, fake_stream, fake_regression,
        fake_detector, fake_threshold,
    ):
        """Все зависимости сохраняются в атрибутах."""
        monitor = PriceMonitor(
            fake_settings, fake_stream, fake_regression,
            fake_detector, fake_threshold,
        )
        assert monitor._settings is fake_settings
        assert monitor._stream is fake_stream
        assert monitor._regression is fake_regression
        assert monitor._detector is fake_detector
        assert monitor._threshold_calc is fake_threshold

    def test_last_prices_are_none(
        self, fake_settings, fake_stream, fake_regression,
        fake_detector, fake_threshold,
    ):
        """_last_eth и _last_btc = None при создании."""
        monitor = PriceMonitor(
            fake_settings, fake_stream, fake_regression,
            fake_detector, fake_threshold,
        )
        assert monitor._last_eth is None
        assert monitor._last_btc is None

    def test_prev_minute_prices_are_none(
        self, fake_settings, fake_stream, fake_regression,
        fake_detector, fake_threshold,
    ):
        """_prev_minute_eth и _prev_minute_btc = None."""
        monitor = PriceMonitor(
            fake_settings, fake_stream, fake_regression,
            fake_detector, fake_threshold,
        )
        assert monitor._prev_minute_eth is None
        assert monitor._prev_minute_btc is None

    def test_timers_are_zero(
        self, fake_settings, fake_stream, fake_regression,
        fake_detector, fake_threshold,
    ):
        """Все таймеры = 0.0 при создании."""
        monitor = PriceMonitor(
            fake_settings, fake_stream, fake_regression,
            fake_detector, fake_threshold,
        )
        assert monitor._last_regression_ts == 0.0
        assert monitor._last_beta_update_ts == 0.0
        assert monitor._last_alert_ts == 0.0

    def test_db_fields_are_none(
        self, fake_settings, fake_stream, fake_regression,
        fake_detector, fake_threshold,
    ):
        """Все поля БД = None при создании."""
        monitor = PriceMonitor(
            fake_settings, fake_stream, fake_regression,
            fake_detector, fake_threshold,
        )
        assert monitor._db is None
        assert monitor._alert_repo is None
        assert monitor._beta_repo is None
        assert monitor._symbol_repo is None
        assert monitor._eth_symbol_id is None
        assert monitor._btc_symbol_id is None

    def test_create_with_enable_database_true(
        self, fake_settings, fake_stream, fake_regression,
        fake_detector, fake_threshold,
    ):
        """enable_database=True — объект создаётся (БД подключается в _setup_database)."""
        fake_settings.enable_database = True
        monitor = PriceMonitor(
            fake_settings, fake_stream, fake_regression,
            fake_detector, fake_threshold,
        )
        assert monitor._db is None   # ещё не подключена

    def test_two_instances_are_independent(
        self, fake_settings, fake_stream, fake_regression,
        fake_detector, fake_threshold,
    ):
        """Два объекта не разделяют состояние."""
        a = PriceMonitor(
            fake_settings, fake_stream, fake_regression,
            fake_detector, fake_threshold,
        )
        b = PriceMonitor(
            fake_settings, fake_stream, fake_regression,
            fake_detector, fake_threshold,
        )
        a._last_eth = 3400.0
        assert b._last_eth is None

    def test_dependencies_not_created_internally(
        self, fake_settings, fake_stream, fake_regression,
        fake_detector, fake_threshold,
    ):
        """PriceMonitor не создаёт зависимости — только сохраняет."""
        monitor = PriceMonitor(
            fake_settings, fake_stream, fake_regression,
            fake_detector, fake_threshold,
        )
        # Проверяем, что это ровно переданные объекты (id)
        assert id(monitor._stream) == id(fake_stream)
        assert id(monitor._regression) == id(fake_regression)
        assert id(monitor._detector) == id(fake_detector)
        assert id(monitor._threshold_calc) == id(fake_threshold)

    def test_stop_calls_stream_stop(
        self, fake_settings, fake_stream, fake_regression,
        fake_detector, fake_threshold,
    ):
        """stop() вызывает stream.stop()."""
        monitor = PriceMonitor(
            fake_settings, fake_stream, fake_regression,
            fake_detector, fake_threshold,
        )
        monitor.stop()
        fake_stream.stop.assert_called_once()