"""
Platform Settings & Configuration for CHAOS-INTEL Backend (Person 3).
Loads settings from environment variables with strong type validation.
"""

from __future__ import annotations
import os
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

_WORKSPACE_ROOT = Path(__file__).resolve().parents[3]
_DEFAULT_DB = (_WORKSPACE_ROOT / "chaos_intel.db").as_posix()


class Settings(BaseSettings):
    PROJECT_NAME: str = "CHAOS-INTEL Resilience Platform"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: str = Field(default="local")
    DEBUG: bool = Field(default=True)
    SECRET_KEY: str = Field(default="dev_secret_key_change_in_production_32bytes_min")

    # Database (uses shared absolute path so API, Worker, and CLI share the same database)
    DATABASE_URL: str = Field(
        default=f"sqlite+aiosqlite:///{_DEFAULT_DB}"
    )

    # Redis
    REDIS_URL: str = Field(default="redis://localhost:6379/0")

    # MinIO / S3
    S3_ENDPOINT: str = Field(default="http://localhost:9000")
    S3_BUCKET_NAME: str = Field(default="chaos-evidence")
    S3_ACCESS_KEY: str = Field(default="minioadmin")
    S3_SECRET_KEY: str = Field(default="minioadmin")

    # Observability
    PROMETHEUS_URL: str = Field(default="http://localhost:9090")
    LOKI_URL: str = Field(default="http://localhost:3100")

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
    ]

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
