from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, Field


class ExperimentRunRequest(BaseModel):
    manifest_id: str
    model_ids: list[str] = Field(min_length=1)
    prompt_ids: Optional[list[str]] = None
    params: dict[str, Any] = Field(default_factory=dict)
    resume: bool = True
    max_retries: int = 1
    run_id: Optional[str] = None
