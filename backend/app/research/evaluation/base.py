from __future__ import annotations

from dataclasses import dataclass, asdict, field
from enum import Enum
from typing import Any


class Outcome(str, Enum):
    CORRECT = "CORRECT"
    INCORRECT = "INCORRECT"
    UNSCORABLE = "UNSCORABLE"


@dataclass
class EvalResult:
    outcome: Outcome
    score: float | None  # 1.0/0.0 or None for unscorable
    extracted_answer: Any = None
    expected_answer: Any = None
    matched: bool | None = None
    reason: str | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["outcome"] = self.outcome.value
        return d


def ok_result(extracted: Any, expected: Any, reason: str = "match", details: dict | None = None) -> EvalResult:
    return EvalResult(Outcome.CORRECT, 1.0, extracted, expected, True, reason, details or {})


def bad_result(extracted: Any, expected: Any, reason: str = "mismatch", details: dict | None = None) -> EvalResult:
    return EvalResult(Outcome.INCORRECT, 0.0, extracted, expected, False, reason, details or {})


def unscorable_result(extracted: Any, expected: Any, reason: str, details: dict | None = None) -> EvalResult:
    return EvalResult(Outcome.UNSCORABLE, None, extracted, expected, None, reason, details or {})
