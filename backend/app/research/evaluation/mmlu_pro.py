from __future__ import annotations

from typing import Any

from .base import EvalResult, ok_result, bad_result, unscorable_result
from .extractors import is_unscorable_generation, text_of, extract_mmlu_choice


def _expected(cell: dict[str, Any]) -> tuple[str | None, int | None]:
    ref = cell.get("reference_answer")
    # runner stores reference_answer as answer field value (often letter) per dataset loader
    n = None
    # try to infer num choices from manifest record embedded? not stored in result; use 10 default
    if isinstance(ref, str) and ref.strip():
        return ref.strip().upper()[:1], n
    if isinstance(ref, dict):
        for k in ("answer", "label", "gold"):
            if ref.get(k) is not None:
                return str(ref[k]).strip().upper()[:1], n
    return None, n


def evaluate(cell: dict[str, Any]) -> EvalResult:
    bad, reason = is_unscorable_generation(cell)
    expected, n = _expected(cell)
    if not expected or expected not in "ABCDEFGHIJ":
        return unscorable_result(None, cell.get("reference_answer"), "missing_or_invalid_expected_choice")
    if bad:
        return unscorable_result(None, expected, reason or "unscorable_generation")
    extracted = extract_mmlu_choice(text_of(cell), num_choices=10)
    if extracted is None:
        return unscorable_result(None, expected, "no_choice_extracted")
    if extracted == expected:
        return ok_result(extracted, expected, "choice_match")
    return bad_result(extracted, expected, "choice_mismatch")
