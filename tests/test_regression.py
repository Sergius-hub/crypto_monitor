"""Тесты IncrementalRegression: только создание объекта."""
import pytest

from src.analysis.regression import IncrementalRegression, RegressionResult


class TestIncrementalRegressionCreation:
    """Тесты создания объекта IncrementalRegression."""

    def test_create_with_window_size(self):
        """Объект создаётся с переданным window_size."""
        reg = IncrementalRegression(window_size=100)
        assert reg is not None
        assert reg.count == 0

    def test_window_size_stored(self):
        """window_size сохраняется в _window_size."""
        reg = IncrementalRegression(window_size=42)
        assert reg._window_size == 42

    def test_deque_maxlen_respected(self):
        """deque создаётся с maxlen=window_size."""
        reg = IncrementalRegression(window_size=500)
        assert reg._window.maxlen == 500

    def test_window_is_empty_on_creation(self):
        """Окно пусто сразу после создания."""
        reg = IncrementalRegression(window_size=100)
        assert len(reg._window) == 0
        assert reg.count == 0

    def test_all_sums_are_zero_on_creation(self):
        """Все инкрементальные суммы инициализированы нулём."""
        reg = IncrementalRegression(window_size=100)
        assert reg._sum_x == 0.0
        assert reg._sum_y == 0.0
        assert reg._sum_xy == 0.0
        assert reg._sum_x2 == 0.0
        assert reg._sum_y2 == 0.0

    def test_two_instances_are_independent(self):
        """Два объекта не разделяют состояние."""
        a = IncrementalRegression(window_size=10)
        b = IncrementalRegression(window_size=10)
        assert a._window is not b._window
        assert a._sum_x == b._sum_x == 0.0

    def test_create_with_window_size_one(self):
        """window_size=1 — граничный случай, объект создаётся."""
        reg = IncrementalRegression(window_size=1)
        assert reg._window.maxlen == 1
        assert reg.count == 0

    def test_create_with_large_window_size(self):
        """Большой window_size — объект создаётся."""
        reg = IncrementalRegression(window_size=1_000_000)
        assert reg._window.maxlen == 1_000_000
        assert reg.count == 0

    def test_create_with_zero_window_size(self):
        """window_size=0 — deque(maxlen=0), объект создаётся (валидации нет)."""
        reg = IncrementalRegression(window_size=0)
        assert reg._window.maxlen == 0
        assert reg.count == 0

    def test_create_with_negative_window_size(self):
        """Отрицательный window_size — объект создаётся (валидации нет)."""
        # deque(maxlen=-1) → ValueError, проверим поведение
        with pytest.raises(ValueError):
            IncrementalRegression(window_size=-1)

    def test_count_property_returns_int(self):
        """property count возвращает int."""
        reg = IncrementalRegression(window_size=100)
        assert isinstance(reg.count, int)
        assert reg.count == 0

    def test_regressionresult_is_dataclass(self):
        """RegressionResult — dataclass с ожидаемыми полями."""
        res = RegressionResult(
            alpha=0.001,
            beta=1.2,
            r_squared=0.85,
            n_samples=1000,
            is_valid=True,
        )
        assert res.alpha == 0.001
        assert res.beta == 1.2
        assert res.r_squared == 0.85
        assert res.n_samples == 1000
        assert res.is_valid is True

    def test_regressionresult_defaults(self):
        """RegressionResult без аргументов — все поля обязательны (dataclass)."""
        with pytest.raises(TypeError):
            RegressionResult()   # все поля обязательны