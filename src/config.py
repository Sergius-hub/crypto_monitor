"""Конфигурация приложения через переменные окружения."""
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    binance_ws_url: str = "wss://fstream.binance.com/market/ws"
    eth_symbol: str = "ethusdt"
    btc_symbol: str = "btcusdt"

    regression_window_days: int = Field(default=7, ge=1, le=90)
    regression_tick_seconds: int = Field(default=60, ge=1, le=3600)
    beta_update_interval_seconds: int = Field(default=3600, ge=60)
    min_samples_for_beta: int = Field(default=1000, ge=100)

    detection_window_minutes: int = Field(default=60, ge=1, le=1440)
    alert_threshold_percent: float = Field(default=1.0, gt=0)
    adaptive_threshold_sigma: float = Field(default=2.0, ge=1)
    alert_cooldown_seconds: int = Field(default=300, ge=0)

    database_url: str = (
        "postgresql+asyncpg://postgres:postgres@localhost:5432/crypto_monitor_db"
    )
    enable_database: bool = False

    log_level: str = "INFO"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

    @property
    def regression_window_seconds(self) -> int:
        return self.regression_window_days * 24 * 3600

    @property
    def regression_window_points(self) -> int:
        """Окно регрессии в минутных доходностях."""
        return self.regression_window_days * 24 * 60

    @property
    def detection_window_seconds(self) -> int:
        return self.detection_window_minutes * 60


@lru_cache()
def get_settings() -> Settings:
    return Settings()