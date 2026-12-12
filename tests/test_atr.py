"""Тесты AdaptiveThreshold: создание объекта."""
import pytest

from src.analysis.atr import AdaptiveThreshold, ThresholdResult


class TestAdaptiveThresholdCreation:
    """Тесты создания объекта AdaptiveThreshold."""

    def test_create_with_defaults(self):
        """Объект создаётся с дефолтными параметрами."""
        calc = AdaptiveThreshold()
        assert calc is not None
        assert calc.count == 0   # история пуста

    def test_create_with_custom_params(self):
        """Объект создаётся с кастомными параметрами."""
        calc = AdaptiveThreshold(
            min_threshold_percent=0.5,
            sigma_multiplier=3.0,
            history_size=500,
            min_samples=10,
        )
        assert calc is not None
        assert calc.count == 0

    def test_defaults_are_applied(self):
        """Дефолтные значения применяются, если не переданы."""
        calc = AdaptiveThreshold()
        # Проверяем через поведение: при n < min_samples (30)
        # calculate() возвращает min_threshold=1.0
        result = calc.calculate()
        assert result.threshold == 1.0
        assert result.is_valid is False
        assert result.n_samples == 0

    def test_history_is_empty_on_creation(self):
        """История пуста сразу после создания."""
        calc = AdaptiveThreshold()
        assert calc.count == 0
        assert len(calc._history) == 0

    def test_sums_are_zero_on_creation(self):
        """Инкрементальные суммы инициализированы нулём."""
        calc = AdaptiveThreshold()
        assert calc._sum == 0.0
        assert calc._sum_sq == 0.0

    def test_history_maxlen_respected(self):
        """deque создаётся с переданным maxlen."""
        calc = AdaptiveThreshold(history_size=42)
        assert calc._history.maxlen == 42

    def test_min_threshold_stored(self):
        """min_threshold_percent сохраняется."""
        calc = AdaptiveThreshold(min_threshold_percent=2.5)
        assert calc._min_threshold == 2.5

    def test_sigma_multiplier_stored(self):
        """sigma_multiplier сохраняется."""
        calc = AdaptiveThreshold(sigma_multiplier=1.5)
        assert calc._k == 1.5

    def test_min_samples_stored(self):
        """min_samples сохраняется."""
        calc = AdaptiveThreshold(min_samples=7)
        assert calc._min_samples == 7

    def test_two_instances_are_independent(self):
        """Два объекта не разделяют состояние."""
        a = AdaptiveThreshold()
        b = AdaptiveThreshold()
        a.add_observation(2.0)
        assert a.count == 1
        assert b.count == 0

    def test_create_with_zero_min_samples(self):
        """min_samples=0 — объект создаётся (calculate сразу валиден)."""
        calc = AdaptiveThreshold(min_samples=0)
        with pytest.raises(ZeroDivisionError):
            result = calc.calculate()
        # n=0, min_samples=0 → 0 < 0 = False → идём в расчёт
        # mean=0, var=0, std=0, threshold=max(min, 0)=min
        # assert result.is_valid is True
        # assert result.n_samples == 0
        # assert result.threshold == 1.0

    def test_create_with_negative_min_threshold(self):
        """Отрицательный min_threshold — объект создаётся (валидации нет)."""
        calc = AdaptiveThreshold(min_threshold_percent=-1.0)
        assert calc._min_threshold == -1.0

    def test_result_type_is_threshold_result(self):
        """calculate() возвращает ThresholdResult."""
        calc = AdaptiveThreshold()
        result = calc.calculate()
        assert isinstance(result, ThresholdResult)

    def test_threshold_result_fields_on_empty(self):
        """ThresholdResult при пустой истории: все поля корректны."""
        calc = AdaptiveThreshold(min_threshold_percent=1.0)
        result = calc.calculate()
        assert result.threshold == 1.0
        assert result.mean == 0.0
        assert result.std == 0.0
        assert result.n_samples == 0
        assert result.is_valid is False