from functools import lru_cache
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "URL X-RAY"
    app_env: str = Field(default="development", alias="APP_ENV")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    allowed_origins: str = Field(default="http://localhost:3000", alias="ALLOWED_ORIGINS")

    database_url: str = Field(
        default="postgresql+asyncpg://urlxray:change_me_local_dev_password@localhost:5432/urlxray",
        alias="DATABASE_URL",
    )

    scanner_enabled: bool = Field(default=True, alias="SCANNER_ENABLED")
    scan_max_redirects: int = Field(default=10, alias="SCAN_MAX_REDIRECTS")
    scan_connect_timeout_seconds: float = Field(default=5.0, alias="SCAN_CONNECT_TIMEOUT_SECONDS")
    scan_read_timeout_seconds: float = Field(default=8.0, alias="SCAN_READ_TIMEOUT_SECONDS")
    scan_total_timeout_seconds: float = Field(default=25.0, alias="SCAN_TOTAL_TIMEOUT_SECONDS")
    scan_max_response_bytes: int = Field(default=65536, alias="SCAN_MAX_RESPONSE_BYTES")
    rate_limit_requests_per_minute: int = Field(default=20, alias="RATE_LIMIT_REQUESTS_PER_MINUTE")
    scan_retention_days: int = Field(default=30, alias="SCAN_RETENTION_DAYS")

    google_safe_browsing_api_key: str = Field(default="", alias="GOOGLE_SAFE_BROWSING_API_KEY")
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-flash", alias="GEMINI_MODEL")

    worker_poll_interval_seconds: float = Field(default=1.5, alias="WORKER_POLL_INTERVAL_SECONDS")
    worker_lease_seconds: int = Field(default=60, alias="WORKER_LEASE_SECONDS")
    worker_max_attempts: int = Field(default=3, alias="WORKER_MAX_ATTEMPTS")

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

    @property
    def config_dir(self) -> Path:
        return Path(__file__).resolve().parents[2] / "config"


@lru_cache
def get_settings() -> Settings:
    return Settings()
