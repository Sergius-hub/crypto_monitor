"""Тесты IncrementalRegression: функциональность (по одному на ветку)."""
import math

import pytest

from src.analysis.regression import IncrementalRegression, RegressionResult


# ---------- add ----------

def test_add_single_point():
    """add() добавляет точку, суммы обновляются."""
    reg = IncrementalRegression(window_size=10)
    reg.add(1.0, 2.0)
    assert reg.count == 1
    assert reg._sum_x == 1.0
    assert reg._sum_y == 2.0
    assert reg._sum_xy == 2.0
    assert reg._sum_x2 == 1.0
    assert reg._sum_y2 == 4.0


def test_add_evicts_oldest():
    """При переполнении окна старые точки вытесняются, суммы корректны."""
    reg = IncrementalRegression(window_size=2)
    reg.add(1.0, 2.0)
    reg.add(3.0, 4.0)
    reg.add(5.0, 6.0)   # вытесняет (1, 2)
    assert reg.count == 2
    # Σx = 3 + 5 = 8, Σy = 4 + 6 = 10
    assert reg._sum_x == 8.0
    assert reg._sum_y == 10.0
    # Σxy = 3*4 + 5*6 = 12 + 30 = 42
    assert reg._sum_xy == 42.0


# ---------- fit: недостаточно данных ----------

def test_fit_insufficient_data():
    """n < min_samples → β=1.0, is_valid=False."""
    reg = IncrementalRegression(window_size=100)
    reg.add(1.0, 2.0)
    result = reg.fit(min_samples=10)
    assert result.is_valid is False
    assert result.beta == 1.0
    assert result.alpha == 0.0
    assert result.r_squared == 0.0
    assert result.n_samples == 1


# ---------- fit: идеальная корреляция ----------

def test_fit_perfect_linear():
    """y = 2x → β=2, R²=1."""
    reg = IncrementalRegression(window_size=100)
    for i in range(50):
        x = 0.001 * (i % 10 - 5)
        y = 2.0 * x
        reg.add(x, y)

    result = reg.fit(min_samples=10)
    assert result.is_valid is True
    assert result.beta == pytest.approx(2.0, abs=1e-9)
    assert result.r_squared == pytest.approx(1.0, abs=1e-9)
    assert result.n_samples == 50


# ---------- fit: нулевая корреляция ----------

def test_fit_no_correlation():
    """x и y независимы → β≈0."""
    reg = IncrementalRegression(window_size=100)
    for i in range(100):
        x = 0.001 * (i % 20 - 10)
        y = 0.0005 if i % 2 == 0 else -0.0005
        reg.add(x, y)

    result = reg.fit(min_samples=10)
    assert result.is_valid is True
    assert abs(result.beta) < 0.5


# ---------- fit: вырожденный случай (var=0) ----------

def test_fit_zero_variance_x():
    """x не меняется → denom≈0 → is_valid=False, β=1.0."""
    reg = IncrementalRegression(window_size=100)
    for _ in range(50):
        reg.add(0.0, 0.01)

    result = reg.fit(min_samples=10)
    assert result.is_valid is False
    assert result.beta == 1.0


def test_fit_zero_variance_y():
    """y не меняется → R²=0, но β вычислима."""
    reg = IncrementalRegression(window_size=100)
    for i in range(50):
        reg.add(0.001 * i, 0.0)

    result = reg.fit(min_samples=10)
    # β вычисляется (denom > 0), но R²=0 из-за var_y=0
    assert result.is_valid is True
    assert result.r_squared == 0.0


# ---------- fit: инкрементальная консистентность ----------

def test_fit_matches_batch():
    """Инкрементальный fit() совпадает с пакетным МНК."""
    reg = IncrementalRegression(window_size=100)
    xs = [0.001 * (i % 7 - 3) for i in range(50)]
    ys = [0.002 * (i % 5 - 2) for i in range(50)]
    for x, y in zip(xs, ys):
        reg.add(x, y)

    result = reg.fit(min_samples=10)

    n = len(xs)
    sx, sy = sum(xs), sum(ys)
    sxy = sum(x * y for x, y in zip(xs, ys))
    sx2 = sum(x * x for x in xs)
    expected_beta = (n * sxy - sx * sy) / (n * sx2 - sx ** 2)

    assert result.beta == pytest.approx(expected_beta, abs=1e-12)


# ---------- count ----------

def test_count_reflects_window_size():
    """count == len(window), не больше maxlen."""
    reg = IncrementalRegression(window_size=5)
    for i in range(10):
        reg.add(float(i), float(i))
    assert reg.count == 5


# ---------- clear ----------

def test_clear_resets_state():
    """clear() обнуляет окно и суммы."""
    reg = IncrementalRegression(window_size=10)
    for i in range(5):
        reg.add(float(i), float(i) * 2)

    reg.clear()

    assert reg.count == 0
    assert reg._sum_x == 0.0
    assert reg._sum_y == 0.0
    assert reg._sum_xy == 0.0
    assert reg._sum_x2 == 0.0
    assert reg._sum_y2 == 0.0


# ---------- RegressionResult dataclass ----------

def test_regression_result_fields():
    """RegressionResult хранит все поля."""
    res = RegressionResult(
        alpha=0.001, beta=1.2, r_squared=0.85,
        n_samples=100, is_valid=True,
    )
    assert res.alpha == 0.001
    assert res.beta == 1.2
    assert res.r_squared == 0.85
    assert res.n_samples == 100
    assert res.is_valid is True