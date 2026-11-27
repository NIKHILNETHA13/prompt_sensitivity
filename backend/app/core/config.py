"""Application settings loaded from environment (.env). No secrets hardcoded."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env")


class Settings(BaseModel):
    app_name: str = Field(default="AIML-141 Prompt Sensitivity Platform")
    app_env: str = Field(default="development")
    app_debug: bool = Field(default=True)
    app_host: str = Field(default="127.0.0.1")
    app_port: int = Field(default=8000)
    log_level: str = Field(default="INFO")

    @property
    def frontend_dir(self) -> Path:
        return PROJECT_ROOT / "frontend"

    @property
    def data_dir(self) -> Path:
        return PROJECT_ROOT / "data"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    def _b(v: str | None, d: bool) -> bool:
        if v is None:
            return d
        return v.strip().lower() in {"1", "true", "yes", "on"}

    return Settings(
        app_name=os.getenv("APP_NAME", "AIML-141 Prompt Sensitivity Platform"),
        app_env=os.getenv("APP_ENV", "development"),
        app_debug=_b(os.getenv("APP_DEBUG"), True),
        app_host=os.getenv("APP_HOST", "127.0.0.1"),
        app_port=int(os.getenv("APP_PORT", "8000")),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
    )
