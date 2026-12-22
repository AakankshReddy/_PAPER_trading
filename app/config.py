"""Validated application settings loaded from the environment."""

from decimal import Decimal
from functools import lru_cache

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: str = "development"
    database_url: str
    jwt_secret_key: SecretStr
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    initial_cash: Decimal = Decimal("100000.00")
    demo_mode: bool = True
    price_cache_ttl_seconds: int = 30
    max_price_age_seconds: int = 120
    brokerage_per_order: Decimal = Decimal("0.00")
    stt_delivery_rate: Decimal = Decimal("0.001")
    nse_cash_rate: Decimal = Decimal("0.0000307")
    sebi_turnover_rate: Decimal = Decimal("0.000001")
    stamp_duty_buy_rate: Decimal = Decimal("0.00015")
    gst_service_rate: Decimal = Decimal("0.18")
    scheduler_enabled: bool = False
    alert_poll_interval_seconds: int = 60
    log_level: str = "INFO"

    @field_validator("initial_cash")
    @classmethod
    def initial_cash_must_be_nonnegative(cls, value: Decimal) -> Decimal:
        if value < 0:
            raise ValueError("initial_cash must not be negative")
        return value

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_jwt_secret(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value().encode("utf-8")) < 32:
            raise ValueError("jwt_secret_key must be at least 32 bytes")
        return value

    @field_validator("jwt_algorithm")
    @classmethod
    def validate_jwt_algorithm(cls, value: str) -> str:
        if value != "HS256":
            raise ValueError("jwt_algorithm must be HS256")
        return value

    @field_validator(
        "access_token_expire_minutes",
        "max_price_age_seconds",
        "alert_poll_interval_seconds",
    )
    @classmethod
    def positive_duration(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("duration settings must be positive")
        return value

    @field_validator("price_cache_ttl_seconds")
    @classmethod
    def nonnegative_cache_ttl(cls, value: int) -> int:
        if value < 0:
            raise ValueError("price_cache_ttl_seconds must not be negative")
        return value

    @field_validator(
        "brokerage_per_order",
        "stt_delivery_rate",
        "nse_cash_rate",
        "sebi_turnover_rate",
        "stamp_duty_buy_rate",
        "gst_service_rate",
    )
    @classmethod
    def nonnegative_charge_settings(cls, value: Decimal) -> Decimal:
        if value < 0:
            raise ValueError("charge settings must not be negative")
        return value


@lru_cache
def get_settings() -> Settings:
    """Return one validated settings instance per process."""
    return Settings()
