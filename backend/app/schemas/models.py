from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class ModelConfig(BaseModel):
    id: str
    provider: str
    display_name: Optional[str] = None
    model: str
    hosting: str = "hosted"
    api_base: Optional[str] = None
    api_key_env: Optional[str] = None
    default_params: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = False
    free_tier_only: bool = True
    timeout_seconds: int = 60
    max_retries: int = 2
    notes: Optional[str] = None


class TestRequest(BaseModel):
    prompt: str = "Reply with the word: pong"
    params: dict[str, Any] = Field(default_factory=dict)
