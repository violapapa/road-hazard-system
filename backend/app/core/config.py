from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, PostgresDsn, RedisDsn, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Environment-backed application settings."""

    database_url: PostgresDsn
    jwt_secret_key: SecretStr = Field(min_length=32)
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    access_token_expire_minutes: int = Field(default=15, ge=1, le=1440)
    refresh_token_expire_days: int = Field(default=7, ge=1, le=90)
    celery_broker_url: RedisDsn = RedisDsn("redis://127.0.0.1:6379/0")
    celery_result_backend: RedisDsn = RedisDsn("redis://127.0.0.1:6379/1")
    celery_result_expires_seconds: int = Field(default=3600, ge=60, le=86400)
    enable_debug_endpoints: bool = True
    storage_root: Path = PROJECT_ROOT / "storage"
    max_video_upload_size_bytes: int = 500 * 1024 * 1024
    max_telemetry_upload_size_bytes: int = 50 * 1024 * 1024
    upload_chunk_size_bytes: int = 1024 * 1024
    mock_processing_delay_seconds: int = Field(default=3, ge=0, le=60)
    ai_pipeline_mode: Literal["mock", "real"] = "mock"
    ai_model_weights_path: Path = (
        PROJECT_ROOT / "backend/app/infrastructure/ai/weights/best.pt"
    )
    frame_sample_fps: float = Field(default=2.0, gt=0, le=5)
    max_processing_attempts: int = Field(default=3, ge=1, le=10)
    processing_retry_delay_seconds: int = Field(default=5, ge=0, le=3600)
    simulate_ai_failure: bool = False

    @field_validator("storage_root", "ai_model_weights_path", mode="after")
    @classmethod
    def resolve_project_path(cls, value: Path) -> Path:
        """Resolve relative local paths consistently from the repository root."""
        return value if value.is_absolute() else (PROJECT_ROOT / value).resolve()

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )


@lru_cache
def get_settings() -> Settings:
    """Return the validated process-wide settings instance."""

    return Settings()  # type: ignore[call-arg]
