from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Protocol


@dataclass
class LLMResponse:
    ok: bool
    text: str
    provider: str
    model: str
    model_id: str
    hosting: str = "hosted"
    latency_ms: float | None = None
    usage: dict[str, Any] | None = None
    finish_reason: str | None = None
    status_code: int | None = None
    raw: dict[str, Any] | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class BaseLLMAdapter(Protocol):
    model_id: str
    provider: str
    model: str

    def generate(self, prompt: str, params: dict[str, Any] | None = None) -> LLMResponse:
        ...
