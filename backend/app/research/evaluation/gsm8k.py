from __future__ import annotations

from typing import Any

from .base import EvalResult, ok_result, bad_result, unscorable_result
from .extractors import is_unscorable_generation, text_of, extract_last_number, extract_gsm8k_gold


def evaluate(cell: dict[str, Any]) -> EvalResult:
    bad, reason = is_unscorable_generation(cell)
    expected = extract_gsm8k_gold(cell.get("reference_answer"))
    if expected is None:
        return unscorable_result(None, cell.get("reference_answer"), "missing_expected_answer")
    if bad:
        return unscorable_result(None, expected, reason or "unscorable_generation")
    extracted = extract_last_number(text_of(cell))
    if extracted is None:
        return unscorable_result(None, expected, "no_numeric_answer_extracted")
    if extracted == expected:
        return ok_result(extracted, expected, "numeric_match")
    return bad_result(extracted, expected, "numeric_mismatch")
