from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    environment: Literal["development", "test", "production"] = "production"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    database_url: SecretStr = SecretStr("sqlite:///./trustpay.db")
    analysis_execution_timeout_seconds: float = Field(default=15, gt=0, le=16)
    analysis_idempotency_key: SecretStr | None = None
    login_per_minute: int = Field(default=12, ge=1, le=600)
    analysis_per_minute: int = Field(default=90, ge=1, le=600)
    lab_per_minute: int = Field(default=120, ge=1, le=600)
    prototype_assessment: bool = False
    database_echo: bool = False
    recipient_hmac_key: SecretStr | None = None
    cors_origins: list[str] = []

    @field_validator("cors_origins")
    @classmethod
    def explicit_origins(cls, origins: list[str]) -> list[str]:
        if any(
            "*" in origin or not origin.startswith(("http://", "https://"))
            for origin in origins
        ):
            raise ValueError("Use explicit HTTP or HTTPS origins")
        return origins
