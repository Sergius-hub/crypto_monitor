"""Адаптивный порог через инкрементальные моменты."""
from collections import deque
from dataclasses import dataclass


@dataclass
class ThresholdResult:
    threshold: float
    mean: float
    std: float
    n_samples: int
    is_valid: bool


class AdaptiveThreshold:
    """μ + k·σ поверх deque, O(1) на добавление."""

    def __init__(
        self,
        min_threshold_percent: float = 1.0,
        sigma_multiplier: float = 2.0,
        history_size: int = 1000,
        min_samples: int = 30,
    ):
        self._min_threshold = min_threshold_percent
        self._k = sigma_multiplier
        self._min_samples = min_samples
        self._history: deque[float] = deque(maxlen=history_size)
        self._sum = 0.0
        self._sum_sq = 0.0

    def add_observation(self, independent_move_percent: float) -> None:
        val = abs(independent_move_percent)
        if len(self._history) == self._history.maxlen:
            old = self._history[0]
            self._sum -= old
            self._sum_sq -= old * old
        self._history.append(val)
        self._sum += val
        self._sum_sq += val * val

    def calculate(self) -> ThresholdResult:
        n = len(self._history)
        if n < self._min_samples:
            return ThresholdResult(
                self._min_threshold, 0.0, 0.0, n, False
            )
        mean = self._sum / n
        var = max(self._sum_sq / n - mean * mean, 0.0)
        std = var ** 0.5
        threshold = max(self._min_threshold, mean + self._k * std)
        return ThresholdResult(threshold, mean, std, n, True)

    @property
    def count(self) -> int:
        return len(self._history)