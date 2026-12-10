"""Инкрементальная линейная регрессия для β."""
import logging
from collections import deque
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class RegressionResult:
    alpha: float
    beta: float
    r_squared: float
    n_samples: int
    is_valid: bool


class IncrementalRegression:
    """ O(1) обновление через инкрементальные суммы.
    Модель: y = α + β·x + ε, где x = r_btc, y = r_eth
    β = (n·Σxy − Σx·Σy) / (n·Σx² − (Σx)²)
    α = (Σy − β·Σx) / n
    """
    def __init__(self, window_size: int):
        self._window_size = window_size
        self._window: deque[tuple[float, float]] = deque(maxlen=window_size)
        self._sum_x = 0.0
        self._sum_y = 0.0
        self._sum_xy = 0.0
        self._sum_x2 = 0.0
        self._sum_y2 = 0.0

    def add(self, x: float, y: float) -> None:
        """Добавляет новое значение в self._window (двусторонняя очередь)."""
        if len(self._window) == self._window.maxlen:
            # Если окно заполнено вытесняем слева одно значение
            old_x, old_y = self._window.popleft()
            # Поддерживаем суммы для быстрого вычисления регрессии
            self._sum_x -= old_x            # Σx - сумма X
            self._sum_y -= old_y            # Σy - сумма Y
            self._sum_xy -= old_x * old_y   # Σxy - сумма произведений XY
            self._sum_x2 -= old_x * old_x   # Σx² - сумма квадратов X
            self._sum_y2 -= old_y * old_y   # Σy² - сумма квадратов Y
        # Добавляем новое значение справа и поддерживаем суммы актуальными
        self._window.append((x, y))
        self._sum_x += x                    # Σx - сумма X
        self._sum_y += y                    # Σy - сумма Y
        self._sum_xy += x * y               # Σxy - сумма произведений XY
        self._sum_x2 += x * x               # Σx² - сумма квадратов X
        self._sum_y2 += y * y               # Σy² - сумма квадратов Y

    def fit(self, min_samples: int = 100) -> RegressionResult:
        """Вычисляем регрессию по методу Наименьших квадратов."""
        n = len(self._window)
        if n < min_samples:
            # Если размер меньше min_samples (1000), то возвращаем регресcию с β = 1.0
            return RegressionResult(0.0, 1.0, 0.0, n, False)

        # Знаменатель формулы β
        denom = n * self._sum_x2 - self._sum_x ** 2
        if abs(denom) < 1e-12:
            # Защита от деления на 0
            return RegressionResult(0.0, 1.0, 0.0, n, False)
        # Расчет
        beta = (n * self._sum_xy - self._sum_x * self._sum_y) / denom
        alpha = (self._sum_y - beta * self._sum_x) / n

        # Вычисляем генеральную дисперсию
        var_x = self._sum_x2 / n - (self._sum_x / n) ** 2
        var_y = self._sum_y2 / n - (self._sum_y / n) ** 2

        # для типа float 0.000000000001 == 0.00
        if var_x < 1e-12 or var_y < 1e-12:
            r_squared = 0.0
        else:
            # cov > 0 движутся в одном направлении, cov < 0 расходятся
            cov = self._sum_xy / n - (self._sum_x / n) * (self._sum_y / n)
            # Квадрат корреляции Пирсона, отношение показывает, какая доля совместного движения объясняется линейной связью.
            # Устанавливает силу связи
            r_squared = cov ** 2 / (var_x * var_y)

        # logger.info(f"Beta: {beta:.2f}, R^2: {r_squared:.2f}")
        # Возвращаем полученный результат
        return RegressionResult(alpha, beta, r_squared, n, True)

    @property
    def count(self) -> int:
        return len(self._window)

    def clear(self) -> None:
        self._window.clear()
        self._sum_x = self._sum_y = 0.0
        self._sum_xy = self._sum_x2 = self._sum_y2 = 0.0