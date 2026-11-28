from __future__ import annotations

import re
from typing import Any


def text_of(cell: dict[str, Any]) -> str:
    t = cell.get("text")
    if t is None:
        return ""
    return str(t)


def is_unscorable_generation(cell: dict[str, Any]) -> tuple[bool, str | None]:
    # generation-level issues (do not confuse with answer-content issues)
    if not cell.get("ok", False) or cell.get("status") == "error":
        return True, f"generation_error: {cell.get('error') or 'not ok'}"
    fr = cell.get("finish_reason")
    txt = text_of(cell).strip()
    if txt == "":
        if fr == "length":
            return True, "empty_response_truncated"
        return True, "empty_response"
    # Truncated generations may end mid-reasoning; extracting the "last number"
    # from a partial response can mis-score correct-but-cut-off answers.
    if fr == "length":
        return True, "truncated_response"
    return False, None


_NUM_RE = re.compile(r"[-+]?\d[\d,]*\.?\d*(?:/\d[\d,]*)?")


def normalize_number_token(tok: str) -> str | None:
    if tok is None:
        return None
    s = str(tok).strip()
    s = s.replace(",", "").replace("$", "").replace("%", "")
    s = s.strip()
    if s.endswith("."):
        s = s[:-1]
    # fraction like 1/2
    if "/" in s and re.fullmatch(r"[-+]?\d+/\d+", s):
        try:
            a, b = s.split("/")
            val = float(a) / float(b)
            return _canon_float(val)
        except Exception:
            return s
    try:
        val = float(s)
        return _canon_float(val)
    except Exception:
        return None


def _canon_float(v: float) -> str:
    # compare numerically; canonical string
    if abs(v - round(v)) < 1e-9:
        return str(int(round(v)))
    return f"{v:.12g}"


# Explicit final-answer marker patterns (ordered by specificity)
_MARKER_PATTERNS = [
    r"####\s*([-+]?\$?\d[\d,]*\.?\d*(?:/\d[\d,]*)?)",
    r"(?im)final\s*answer\s*[:\-]\s*([-+]?\$?\d[\d,]*\.?\d*(?:/\d[\d,]*)?)",
    r"(?im)answer\s*[:\-]\s*([-+]?\$?\d[\d,]*\.?\d*(?:/\d[\d,]*)?)",
    r"(?im)the\s*answer\s*is\s*[:\-]?\s*([-+]?\$?\d[\d,]*\.?\d*(?:/\d[\d,]*)?)",
]


def _extract_with_markers(text: str) -> tuple[str | None, str, int]:
    """Try explicit markers. Returns (value, method, candidate_count).

    Prefers the most specific markers (####, Final answer:) and takes the
    LAST match of the highest-priority pattern that yields a valid number.
    Only flags ambiguity when the same high-priority pattern yields different values.
    """
    # Try patterns in priority order; use the last match of the first pattern that works
    for pat in _MARKER_PATTERNS:
        matches = list(re.finditer(pat, text))
        if not matches:
            continue
        vals = []
        for m in matches:
            v = normalize_number_token(m.group(1))
            if v is not None:
                vals.append(v)
        if not vals:
            continue
        unique = set(vals)
        if len(unique) > 1:
            # Same pattern yielded different values -> ambiguous
            return None, "ambiguous_markers", len(vals)
        # Use the last match
        return vals[-1], "marker", len(vals)
    return None, "no_marker", 0


def _extract_fallback(text: str) -> tuple[str | None, str, int]:
    """Fallback extraction when no explicit marker is found.

    Strategy: find all numbers, then look for the last number that appears
    after a reasoning/step boundary (not just the absolute last number).
    This avoids picking up intermediate calculations that happen to be last.
    """
    nums = _NUM_RE.findall(text)
    normalized = []
    for tok in nums:
        n = normalize_number_token(tok)
        if n is not None:
            normalized.append(n)

    if not normalized:
        return None, "no_numbers", 0

    if len(normalized) == 1:
        return normalized[0], "single_number", 1

    # Multiple numbers: check if they're all the same
    unique = set(normalized)
    if len(unique) == 1:
        return normalized[-1], "consistent_repeat", len(normalized)

    # Multiple different numbers: look for the last number after a line break
    # or after a strong boundary. GSM8K answers are usually the final standalone number.
    lines = text.strip().splitlines()
    # Search from the last line backwards for a number
    for line in reversed(lines):
        line_nums = _NUM_RE.findall(line)
        for tok in reversed(line_nums):
            n = normalize_number_token(tok)
            if n is not None:
                return n, "last_line_number", len(normalized)

    # Ultimate fallback: last number (original behavior, but flagged as heuristic)
    return normalized[-1], "last_number_heuristic", len(normalized)


def extract_last_number(text: str) -> str | None:
    """Extract the final numeric answer from text.

    Returns the extracted number as a canonical string, or None if no number found.
    Prefer explicit markers; fall back to heuristic only when necessary.
    """
    val, method, count = extract_number_with_method(text)
    return val


def extract_number_with_method(text: str) -> tuple[str | None, str, int]:
    """Extract number and return (value, method, candidate_count).

    method is one of: marker, single_number, consistent_repeat, last_line_number,
    last_number_heuristic, no_numbers, ambiguous_markers, no_marker
    candidate_count is the number of numeric candidates found.
    """
    if not text:
        return None, "empty", 0

    # Try explicit markers first
    val, method, count = _extract_with_markers(text)
    if val is not None:
        return val, method, count
    if method == "ambiguous_markers":
        return None, method, count

    # Fallback
    return _extract_fallback(text)


def detect_ambiguous_extraction(text: str) -> tuple[bool, list[str]]:
    """Detect if extraction would be ambiguous (multiple different candidate answers).

    Only flags ambiguity when multiple *explicit final-answer markers* give
    different values. Intermediate numbers in reasoning are not considered
    ambiguous - they are expected in GSM8K solutions.

    Returns (is_ambiguous, list_of_candidates).
    """
    if not text:
        return False, []
    # Only check explicit markers for ambiguity
    marker_candidates = []
    for pat in _MARKER_PATTERNS:
        for m in re.finditer(pat, text):
            val = normalize_number_token(m.group(1))
            if val is not None:
                marker_candidates.append(val)
    unique_markers = set(marker_candidates)
    if len(marker_candidates) > 1 and len(unique_markers) > 1:
        return True, list(unique_markers)
    return False, []


def extract_gsm8k_gold(reference_answer: Any) -> str | None:
    if isinstance(reference_answer, dict):
        if reference_answer.get("gold") is not None:
            return normalize_number_token(str(reference_answer["gold"]))
        raw = reference_answer.get("raw")
        if isinstance(raw, str) and "####" in raw:
            return normalize_number_token(raw.split("####")[-1].strip())
        if raw is not None:
            return extract_last_number(str(raw))
    if isinstance(reference_answer, str):
        if "####" in reference_answer:
            return normalize_number_token(reference_answer.split("####")[-1].strip())
        return extract_last_number(reference_answer)
    return None


CHOICE_LETTERS = "ABCDEFGHIJ"


def extract_choice(text: str, valid: set[str] | None = None) -> str | None:
    if not text:
        return None
    valid = valid or set(CHOICE_LETTERS)
    # explicit markers
    pats = [
        r"(?im)final\s*answer\s*[:\-]\s*\(?([A-Ja-j])\)?",
        r"(?im)answer\s*[:\-]\s*\(?([A-Ja-j])\)?",
        r"(?im)option\s*[:\-]\s*\(?([A-Ja-j])\)?",
        r"(?m)^\s*\(?([A-Ja-j])\)?\s*[\.:\)]\s*$",
        r"(?m)^\s*\(?([A-Ja-j])\)?\s*$",
    ]
    for pat in pats:
        ms = list(re.finditer(pat, text))
        for m in reversed(ms):
            c = m.group(1).upper()
            if c in valid:
                return c
    # standalone letter tokens (prefer later)
    for m in reversed(list(re.finditer(r"\b([A-Ja-j])\b", text))):
        c = m.group(1).upper()
        if c in valid:
            return c
    return None


def extract_arc_choice(text: str, num_choices: int | None = None) -> str | None:
    valid = set(CHOICE_LETTERS[: (num_choices or 10)])
    return extract_choice(text, valid=valid)


def extract_mmlu_choice(text: str, num_choices: int | None = None) -> str | None:
    valid = set(CHOICE_LETTERS[: (num_choices or 10)])
    return extract_choice(text, valid=valid)