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


def extract_last_number(text: str) -> str | None:
    if not text:
        return None
    # prefer explicit "Final answer:" / "####" / "Answer:" markers
    markers = [
        r"####\s*([-+]?\$?\d[\d,]*\.?\d*(?:/\d[\d,]*)?)",
        r"(?im)final\s*answer\s*[:\-]\s*([-+]?\$?\d[\d,]*\.?\d*(?:/\d[\d,]*)?)",
        r"(?im)answer\s*[:\-]\s*([-+]?\$?\d[\d,]*\.?\d*(?:/\d[\d,]*)?)",
    ]
    for pat in markers:
        m = list(re.finditer(pat, text))
        if m:
            n = normalize_number_token(m[-1].group(1))
            if n is not None:
                return n
    nums = _NUM_RE.findall(text)
    for tok in reversed(nums):
        n = normalize_number_token(tok)
        if n is not None:
            return n
    return None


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
            # avoid common false positives in very short context? keep simple but require valid set
            return c
    return None


def extract_arc_choice(text: str, num_choices: int | None = None) -> str | None:
    # ARC uses label keys like A-D, sometimes 1-4 in data but manifest stores answerKey label
    valid = set(CHOICE_LETTERS[: (num_choices or 10)])
    # also accept digit labels mapped in caller if needed; primary extraction letter
    return extract_choice(text, valid=valid)


def extract_mmlu_choice(text: str, num_choices: int | None = None) -> str | None:
    valid = set(CHOICE_LETTERS[: (num_choices or 10)])
    return extract_choice(text, valid=valid)
