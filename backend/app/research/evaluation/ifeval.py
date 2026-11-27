from __future__ import annotations

import re
from collections import Counter
from typing import Any

from .base import EvalResult, ok_result, bad_result, unscorable_result
from .extractors import is_unscorable_generation, text_of


def _split_sentences(text: str) -> list[str]:
    # simple heuristic splitter; IFEval official uses nltk in some impls but we avoid extra deps
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _count_bullets(text: str) -> int:
    return len(re.findall(r"(?m)^\s*(?:[-*•]|\d+[.)])\s+", text))


def _count_placeholders(text: str) -> int:
    # placeholders like [name], [address] etc.
    return len(re.findall(r"\[[^\]\n]{1,80}\]", text))


def _check_instruction(text: str, instr_id: str, kw: dict[str, Any]) -> tuple[bool | None, str]:
    low = text.lower()
    try:
        if instr_id == "keywords:existence":
            keywords = kw.get("keywords") or []
            ok = all(str(k).lower() in low for k in keywords)
            return ok, f"keywords_present={ok}"
        if instr_id == "keywords:forbidden_words":
            forbidden = kw.get("forbidden_words") or []
            ok = all(str(k).lower() not in low for k in forbidden)
            return ok, f"forbidden_absent={ok}"
        if instr_id == "keywords:frequency":
            keyword = str(kw.get("keyword", ""))
            freq = int(kw.get("frequency", 0))
            rel = kw.get("relation", "exactly")  # less than / at least
            count = len(re.findall(re.escape(keyword.lower()), low))
            if rel == "less than":
                ok = count < freq
            elif rel == "at least":
                ok = count >= freq
            else:
                ok = count == freq
            return ok, f"keyword_count={count},need={rel}:{freq}"
        if instr_id == "language:response_language":
            lang = str(kw.get("language", "")).lower()
            # lightweight heuristic: check for common non-english scripts or english dominance
            if lang in ("en", "english"):
                # rough: majority ascii letters
                letters = re.findall(r"[A-Za-z]", text)
                ok = len(letters) >= max(10, int(0.5 * len(re.findall(r"\w", text) or ["x"])))
                return ok, "heuristic_english"
            # for other languages, heuristic by unicode blocks minimal
            return None, f"unsupported_language_check:{lang}"
        if instr_id == "length_constraints:number_words":
            words = re.findall(r"\b\w+\b", text)
            n = len(words)
            rel = kw.get("relation", "at least")
            num = int(kw.get("num_words", 0))
            if rel == "less than":
                ok = n < num
            elif rel == "at most":
                ok = n <= num
            elif rel == "at least":
                ok = n >= num
            else:
                ok = n == num
            return ok, f"words={n},need={rel}:{num}"
        if instr_id == "length_constraints:number_sentences":
            sents = _split_sentences(text)
            n = len(sents)
            rel = kw.get("relation", "at least")
            num = int(kw.get("num_sentences", 0))
            if rel == "less than":
                ok = n < num
            elif rel == "at most":
                ok = n <= num
            elif rel == "at least":
                ok = n >= num
            else:
                ok = n == num
            return ok, f"sentences={n},need={rel}:{num}"
        if instr_id == "length_constraints:number_paragraphs":
            paras = [p for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
            n = len(paras)
            num = int(kw.get("num_paragraphs", 0))
            ok = n == num if kw.get("relation") in (None, "exactly") else n >= num
            return ok, f"paragraphs={n},need={num}"
        if instr_id == "detectable_content:number_placeholders":
            n = _count_placeholders(text)
            num = int(kw.get("num_placeholders", 0))
            rel = kw.get("relation", "at least")
            if rel == "at least":
                ok = n >= num
            elif rel == "less than":
                ok = n < num
            else:
                ok = n == num
            return ok, f"placeholders={n},need={rel}:{num}"
        if instr_id == "detectable_content:postscript":
            marker = kw.get("postscript_marker", "P.S.")
            ok = marker.lower() in low or "p.p.s" in low or bool(re.search(r"(?im)^\s*p\.s\.?\b", text))
            return ok, f"postscript_marker={marker}"
        if instr_id == "detectable_format:number_bullet_lists":
            n = _count_bullets(text)
            num = int(kw.get("num_bullets", 0))
            ok = n == num
            return ok, f"bullets={n},need={num}"
        if instr_id == "detectable_format:title":
            ok = bool(re.search(r"(?m)^\s*#.+", text)) or bool(re.search(r"(?im)^\s*title\s*:", text)) or "<<" in text and ">>" in text
            return ok, "title_present_heuristic"
        if instr_id == "detectable_format:number_highlighted_sections":
            # markdown highlight/emphasis *text* or **text** or _text_
            highlights = re.findall(r"\*[^*\n]+\*|_[^_\n]+_|`[^`\n]+`", text)
            n = len(highlights)
            num = int(kw.get("num_highlights", 0))
            rel = kw.get("relation", "at least")
            if rel == "at least":
                ok = n >= num
            elif rel == "less than":
                ok = n < num
            else:
                ok = n == num
            return ok, f"highlights={n},need={rel}:{num}"
        if instr_id == "detectable_format:json_format":
            try:
                import json
                s = text.strip()
                # try extract fenced json
                m = re.search(r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```", s, re.S)
                if m:
                    s = m.group(1)
                json.loads(s)
                return True, "valid_json"
            except Exception:
                return False, "invalid_json"
        if instr_id == "detectable_format:multiple_sections":
            splitter = kw.get("section_spliter") or kw.get("section_splitter") or "Section"
            num = int(kw.get("num_sections", 0))
            n = len(re.findall(re.escape(str(splitter)), text, re.I))
            ok = n >= num if num else n >= 2
            return ok, f"sections={n},splitter={splitter}"
        if instr_id == "startend:end_checker":
            end = str(kw.get("end_phrase", ""))
            ok = text.rstrip().endswith(end)
            return ok, f"endswith={end!r}"
        if instr_id == "combination:repeat_prompt":
            prompt_to_repeat = str(kw.get("prompt_to_repeat", ""))
            ok = prompt_to_repeat.lower() in low if prompt_to_repeat else False
            return ok, "prompt_repeated"
        if instr_id == "change_case:english_capital":
            rel = kw.get("capital_relation", "all capital")
            if rel == "all capital":
                letters = [c for c in text if c.isalpha()]
                ok = bool(letters) and all(c.isupper() for c in letters)
            else:
                ok = None
            return ok, f"capital_relation={rel}"
        if instr_id == "change_case:english_lowercase":
            letters = [c for c in text if c.isalpha()]
            ok = bool(letters) and all(c.islower() for c in letters)
            return ok, "all_lowercase_letters"
        if instr_id == "punctuation:no_comma":
            ok = "," not in text
            return ok, "no_comma"
    except Exception as e:
        return None, f"checker_error:{type(e).__name__}"
    return None, f"unsupported_instruction:{instr_id}"


def evaluate(cell: dict[str, Any]) -> EvalResult:
    bad, reason = is_unscorable_generation(cell)
    ref = cell.get("reference_answer") or {}
    if not isinstance(ref, dict):
        return unscorable_result(None, ref, "missing_or_invalid_constraints")
    ids = ref.get("instruction_id_list") or []
    kwargs_list = ref.get("kwargs") or []
    if not ids or len(ids) != len(kwargs_list):
        return unscorable_result(None, ref, "missing_or_misaligned_constraints")
    if bad:
        return unscorable_result(None, ref, reason or "unscorable_generation")
    text = text_of(cell)
    checks = []
    unsupported = 0
    failed = 0
    for instr_id, kw in zip(ids, kwargs_list):
        ok, info = _check_instruction(text, str(instr_id), kw or {})
        checks.append({"instruction_id": instr_id, "ok": ok, "info": info})
        if ok is None:
            unsupported += 1
        elif ok is False:
            failed += 1
    details = {"checks": checks, "unsupported": unsupported, "failed": failed, "total": len(ids)}
    if unsupported == len(ids):
        return unscorable_result(None, ref, "all_constraints_unsupported_by_evaluator", details)
    # if any supported constraint fails -> incorrect; if all supported pass -> correct (conservative, reported)
    supported = [c for c in checks if c["ok"] is not None]
    if any(c["ok"] is False for c in supported):
        return bad_result([c for c in checks], ref, "one_or_more_constraints_failed", details)
    if all(c["ok"] is True for c in supported):
        return ok_result([c for c in checks], ref, "all_supported_constraints_passed", details)
    return unscorable_result([c for c in checks], ref, "indeterminate_constraints", details)
