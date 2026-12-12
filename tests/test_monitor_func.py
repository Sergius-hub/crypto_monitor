"""Тесты PriceMonitor: функциональность (по одному на метод)."""
import math
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

import src.analysis.monitor as monitor_mod
from src.analysis.monitor import PriceMonitor
from src.analysis.detector import DetectionResult
from src.analysis.regression import RegressionResult
from src.data.stream import PriceUpdate


# ---------- фикстуры ----------

@pytest.fixture
def settings():
    s = MagicMock()
    s.eth_symbol = "ethusdt"
    s.btc_symbol = "btcusdt"
    s.enable_database = False
    s.database_url = "postgresql+asyncpg://x:y@localhost/db"
    s.regression_tick_seconds = 60
    s.beta_update_interval_seconds = 3600
    s.min_samples_for_beta = 10
    s.alert_cooldown_seconds = 300
    s.regression_window_days = 7
    return s


@pytest.fixture
def monitor(settings):
    detector = MagicMock()
    # ВАЖНО: check_movement по умолчанию возвращает None,
    # чтобы не было f"{MagicMock:.3f}" в print()
    detector.check_movement.return_value = None

    return PriceMonitor(
        settings=settings,
        stream=MagicMock(),
        regression=MagicMock(),
        detector=detector,
        threshold_calc=MagicMock(),
    )


def _ts(minute: int = 0) -> datetime:
    return datetime(2026, 12, 10, 12, minute, 0, tzinfo=timezone.utc)


# ---------- _setup_database ----------

@pytest.mark.asyncio
async def test_setup_database_disabled(monitor, settings):
    """enable_database=False → БД не подключается."""
    settings.enable_database = False
    await monitor._setup_database()
    assert monitor._db is None




# ---------- _on_price_update ----------

@pytest.mark.asyncio
async def test_on_price_update_waits_for_both(monitor):
    """Пока нет обеих цен — выходим, snapshot не добавляется."""
    update = PriceUpdate("ethusdt", 3400.0, _ts())
    await monitor._on_price_update(update)
    monitor._detector.add_snapshot.assert_not_called()


@pytest.mark.asyncio
async def test_on_price_update_adds_snapshot(monitor):
    """Обе цены есть → snapshot добавлен."""
    t = _ts()
    await monitor._on_price_update(PriceUpdate("ethusdt", 3400.0, t))
    await monitor._on_price_update(PriceUpdate("btcusdt", 96000.0, t))
    monitor._detector.add_snapshot.assert_called_once_with(t, 3400.0, 96000.0)


@pytest.mark.asyncio
async def test_on_price_update_minute_tick(monitor):
    """Прошла минута → regression.add с лог-доходностями.

    Порядок тиков ETH/BTC не гарантирован, поэтому проверяем
    только r_eth (r_btc может быть 0, если BTC ещё не обновился).
    """
    t0 = _ts(0)
    t1 = t0 + timedelta(seconds=60)

    # Первый такт: заполняем prev_minute (add не вызывается)
    await monitor._on_price_update(PriceUpdate("ethusdt", 3400.0, t0))
    await monitor._on_price_update(PriceUpdate("btcusdt", 96000.0, t0))
    monitor._regression.add.assert_not_called()

    # Второй такт: add вызывается
    await monitor._on_price_update(PriceUpdate("ethusdt", 3434.0, t1))
    await monitor._on_price_update(PriceUpdate("btcusdt", 96960.0, t1))

    monitor._regression.add.assert_called_once()
    _, r_eth = monitor._regression.add.call_args[0]
    assert r_eth == pytest.approx(math.log(3434.0 / 3400.0), rel=1e-9)


@pytest.mark.asyncio
async def test_on_price_update_beta_recalc(monitor, settings):
    """Прошёл интервал β → fit вызывается, set_beta при is_valid."""
    settings.beta_update_interval_seconds = 0
    monitor._regression.fit.return_value = RegressionResult(
        alpha=0.0, beta=1.2, r_squared=0.9, n_samples=20, is_valid=True
    )
    t = _ts()
    await monitor._on_price_update(PriceUpdate("ethusdt", 3400.0, t))
    await monitor._on_price_update(PriceUpdate("btcusdt", 96000.0, t))

    monitor._regression.fit.assert_called_once()
    monitor._detector.set_beta.assert_called_once_with(1.2)


@pytest.mark.asyncio
async def test_on_price_update_alert_with_cooldown(monitor, settings):
    """Алерт → format_alert, _save_alert; повтор в cooldown — блок."""
    settings.alert_cooldown_seconds = 300
    t = _ts()

    alert = DetectionResult(
        timestamp=t, eth_price=3400.0, btc_price=96000.0,
        start_eth_price=3390.0, start_btc_price=95900.0,
        raw_eth_change_percent=0.3, raw_btc_change_percent=0.1,
        btc_contribution_percent=0.1, independent_change_percent=1.5,
        beta_used=1.0, threshold_used=1.0,
        is_alert=True, direction="up",
    )
    monitor._detector.check_movement.return_value = alert
    monitor._save_alert = AsyncMock()

    await monitor._on_price_update(PriceUpdate("ethusdt", 3400.0, t))
    await monitor._on_price_update(PriceUpdate("btcusdt", 96000.0, t))

    monitor._save_alert.assert_awaited_once_with(alert)
    assert monitor._last_alert_ts == t.timestamp()

    # Повтор через 10 сек → cooldown блокирует
    t2 = t + timedelta(seconds=10)
    await monitor._on_price_update(PriceUpdate("ethusdt", 3401.0, t2))
    await monitor._on_price_update(PriceUpdate("btcusdt", 96001.0, t2))
    assert monitor._save_alert.await_count == 1


# ---------- _save_beta ----------

@pytest.mark.asyncio
async def test_save_beta_no_repo(monitor):
    """Нет репозитория → выход без вызова."""
    monitor._beta_repo = None
    fit = RegressionResult(0.0, 1.2, 0.9, 20, True)
    await monitor._save_beta(fit)


@pytest.mark.asyncio
async def test_save_beta_success(monitor, settings):
    """Репозиторий есть → save_estimate вызывается с полями."""
    monitor._beta_repo = AsyncMock()
    monitor._eth_symbol_id = 1
    monitor._btc_symbol_id = 2
    settings.regression_window_days = 7
    fit = RegressionResult(0.001, 1.2, 0.9, 20, True)

    await monitor._save_beta(fit)

    monitor._beta_repo.save_estimate.assert_awaited_once_with(
        base_id=1, ref_id=2, beta=1.2, alpha=0.001,
        r_squared=0.9, n_samples=20, window_days=7,
    )


# ---------- _save_alert ----------

@pytest.mark.asyncio
async def test_save_alert_no_repo(monitor):
    """Нет репозитория → выход без вызова."""
    monitor._alert_repo = None
    res = MagicMock()
    await monitor._save_alert(res)


@pytest.mark.asyncio
async def test_save_alert_success(monitor):
    """Репозиторий есть → save_alert вызывается с threshold_used."""
    monitor._alert_repo = AsyncMock()
    monitor._eth_symbol_id = 1
    res = MagicMock()
    res.independent_change_percent = 1.5
    res.raw_eth_change_percent = 1.0
    res.raw_btc_change_percent = 0.2
    res.beta_used = 1.2
    res.direction = "up"
    res.threshold_used = 1.0

    await monitor._save_alert(res)

    monitor._alert_repo.save_alert.assert_awaited_once_with(
        symbol_id=1,
        independent_change=1.5,
        raw_eth_change=1.0,
        raw_btc_change=0.2,
        beta_used=1.2,
        direction="up",
        threshold_used=1.0,
    )


# ---------- run ----------

@pytest.mark.asyncio
async def test_run_sets_callback_and_starts(monitor):
    """run() → _setup_database, set_callback, stream.start."""
    monitor._setup_database = AsyncMock()
    monitor._stream.set_callback_on_price = MagicMock()
    monitor._stream.start = AsyncMock()

    await monitor.run()

    monitor._setup_database.assert_awaited_once()
    monitor._stream.set_callback_on_price.assert_called_once_with(
        monitor._on_price_update
    )
    monitor._stream.start.assert_awaited_once()


@pytest.mark.asyncio
async def test_run_disconnects_db_in_finally(monitor):
    """run() → disconnect в finally, даже если stream.start упал."""
    monitor._setup_database = AsyncMock()
    fake_db = AsyncMock()
    monitor._db = fake_db
    monitor._stream.set_callback_on_price = MagicMock()
    monitor._stream.start = AsyncMock(side_effect=RuntimeError("boom"))

    with pytest.raises(RuntimeError):
        await monitor.run()

    fake_db.disconnect.assert_awaited_once()


# ---------- stop ----------

def test_stop_calls_stream_stop(monitor):
    """stop() делегирует в stream.stop()."""
    monitor.stop()
    monitor._stream.stop.assert_called_once()