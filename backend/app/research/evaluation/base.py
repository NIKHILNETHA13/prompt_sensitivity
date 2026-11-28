from __future__ import annotations

from dataclasses import dataclass, asdict, field
from enum import Enum
from typing import Any


class Outcome(str, Enum):
    CORRECT = "CORRECT"
    INCORRECT = "INCORRECT"
    UNSCORABLE = "UNSCORABLE"
    # New granular statuses (v2 evaluator)
    EXTRACTION_FAILURE = "EXTRACTION_FAILURE"
    AMBIGUOUS = "AMBIGUOUS"
    TRUNCATED = "TRUNCATED"
    EMPTY_RESPONSE = "EMPTY_RESPONSE"
    PROVIDER_ERROR = "PROVIDER_ERROR"


@dataclass
class EvalResult:
    outcome: Outcome
    score: float | None  # 1.0/0.0 or None for unscorable
    extracted_answer: Any = None
    expected_answer: Any = None
    matched: bool | None = None
    reason: str | None = None
    details: dict[str, Any] = field(default_factory=dict)
    extraction_method: str | None = None
    extraction_confidence: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["outcome"] = self.outcome.value
        return d


def ok_result(extracted: Any, expected: Any, reason: str = "match", details: dict | None = None,
              method: str | None = None, confidence: str | None = None) -> EvalResult:
    return EvalResult(Outcome.CORRECT, 1.0, extracted, expected, True, reason, details or {},
                      extraction_method=method, extraction_confidence=confidence)


def bad_result(extracted: Any, expected: Any, reason: str = "mismatch", details: dict | None = None,
               method: str | None = None, confidence: str | None = None) -> EvalResult:
    return EvalResult(Outcome.INCORRECT, 0.0, extracted, expected, False, reason, details or {},
                      extraction_method=method, extraction_confidence=confidence)


def unscorable_result(extracted: Any, expected: Any, reason: str, details: dict | None = None,
                      method: str | None = None, confidence: str | None = None) -> EvalResult:
    return EvalResult(Outcome.UNSCORABLE, None, extracted, expected, None, reason, details or {},
                      extraction_method=method, extraction_confidence=confidence)


def extraction_failure_result(extracted: Any, expected: Any, reason: str, details: dict | None = None,
                             method: str | None = None, confidence: str | None = None) -> EvalResult:
    return EvalResult(Outcome.EXTRACTION_FAILURE, None, extracted, expected, None, reason, details or {},
                      extraction_method=method, extraction_confidence=confidence)


def ambiguous_result(extracted: Any, expected: Any, reason: str, details: dict | None = None,
                     method: str | None = None, confidence: str | None = None) -> EvalResult:
    return EvalResult(Outcome.AMBIGUOUS, None, extracted, expected, None, reason, details or {},
                      extraction_method=method, extraction_confidence=confidence)


def truncated_result(extracted: Any, expected: Any, reason: str, details: dict | None = None,
                     method: str | None = None, confidence: str | None = None) -> EvalResult:
    return EvalResult(Outcome.TRUNCATED, None, extracted, expected, None, reason, details or {},
                      extraction_method=method, extraction_confidence=confidence)


def empty_response_result(extracted: Any, expected: Any, reason: str, details: dict | None = None,
                          method: str | None = None, confidence: str | None = None) -> EvalResult:
    return EvalResult(Outcome.EMPTY_RESPONSE, None, extracted, expected, None, reason, details or {},
                      extraction_method=method, extraction_confidence=confidence)


def provider_error_result(extracted: Any, expected: Any, reason: str, details: dict | None = None,
                          method: str | None = None, confidence: str | None = None) -> EvalResult:
    return EvalResult(Outcome.PROVIDER_ERROR, None, extracted, expected, None, reason, details or {},
                      extraction_method=method, extraction_confidence=confidence)