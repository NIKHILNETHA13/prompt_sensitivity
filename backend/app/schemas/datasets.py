from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class DatasetInfo(BaseModel):
    key: str
    name: str
    source: str
    hf_path: str
    hf_config: Optional[str] = None
    description: str
    task_type: str
    answer_format: str
    available_splits: list[str] = []
    approx_download: str = ""
    license_note: str = ""
    zero_cost: bool = True


class SubsetRequest(BaseModel):
    split: str = "test"
    n_questions: int = Field(default=20, ge=1, le=1000)
    seed: int = Field(default=42, ge=0)
    offset: int = Field(default=0, ge=0)
