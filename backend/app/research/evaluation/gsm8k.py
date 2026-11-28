from __future__ import annotations

from typing import Any

from .base import (EvalResult, ok_result, bad_result, unscorable_result,
                    extraction_failure_result, ambiguous_result, truncated_result,
                    empty_response_result, provider_error_result)
from .extractors import (is_unscorable_generation, text_of, extract_number_with_method,
                         extract_gsm8k_gold, detect_ambiguous_extraction)


def evaluate(cell: dict[str, Any]) -> EvalResult:
    # Provider error check
    if not cell.get("ok", False) or cell.get("status") == "error":
        expected = extract_gsm8k_gold(cell.get("reference_answer"))
        return provider_error_result(
            None, expected,
            f"generation_error: {cell.get('error') or 'not ok'}",
            method="none", confidence="none")

    expected = extract_gsm8k_gold(cell.get("reference_answer"))
    if expected is None:
        return unscorable_result(None, cell.get("reference_answer"), "missing_expected_answer",
                                 method="none", confidence="none")

    text = text_of(cell)
    fr = cell.get("finish_reason")

    # Empty response check
    if text.strip() == "":
        if fr == "length":
            return truncated_result(None, expected, "empty_response_truncated",
                                    method="none", confidence="none")
        return empty_response_result(None, expected, "empty_response",
                                    method="none", confidence="none")

    # Truncated response check
    if fr == "length":
        # Try to extract but mark as truncated
        extracted, method, count = extract_number_with_method(text)
        return truncated_result(extracted, expected, "truncated_response",
                                details={"finish_reason": fr, "candidate_count": count},
                                method=method, confidence="low")

    # Normal extraction
    extracted, method, count = extract_number_with_method(text)

    # Ambiguity check
    is_ambig, candidates = detect_ambiguous_extraction(text)
    if is_ambig:
        return ambiguous_result(extracted, expected, "ambiguous_extraction",
                               details={"candidates": candidates, "candidate_count": count},
                               method=method, confidence="low")

    if extracted is None:
        return extraction_failure_result(None, expected, "no_numeric_answer_extracted",
                                        method=method, confidence="none")

    if extracted == expected:
        return ok_result(extracted, expected, "numeric_match",
                         method=method, confidence="high")

    return bad_result(extracted, expected, "numeric_mismatch",
                      method=method, confidence="high")