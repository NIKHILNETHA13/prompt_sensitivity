"""Synthetic/labelled fixture tests for Stage 7 evaluation modules.

IMPORTANT: These are software tests using fabricated responses only.
They do NOT represent research results and must never be mixed with
actual experiment outputs under data/experiments or data/evaluations.
"""

from __future__ import annotations

from backend.app.research.evaluation import gsm8k, mmlu_pro, arc_challenge, ifeval
from backend.app.research.evaluation.base import Outcome
from backend.app.research.evaluation.extractors import (
    extract_last_number,
    extract_choice,
    extract_gsm8k_gold,
    is_unscorable_generation,
)


def _cell(text, dataset_key, task_type, reference_answer, ok=True, status="ok", finish_reason="stop"):
    return {
        "run_id": "fixture_run",
        "dataset_key": dataset_key,
        "task_type": task_type,
        "prompt_id": "P0_BASE",
        "model_id": "fixture_model",
        "ok": ok,
        "status": status,
        "text": text,
        "error": None if ok else "boom",
        "finish_reason": finish_reason,
        "reference_answer": reference_answer,
    }


# --- extraction / helper fixtures ---

def test_gsm8k_extractors_known_and_malformed():
    assert extract_gsm8k_gold({"raw": "...\n#### 52", "gold": "52"}) == "52"
    assert extract_gsm8k_gold("#### 1,234") == "1234"
    assert extract_last_number("Final answer: 3/4") == "0.75"
    assert extract_last_number("no numbers here") is None
    assert extract_last_number("ambiguous 10 and 20") == "20"  # last-number heuristic


def test_choice_extraction_and_ambiguity():
    assert extract_choice("The answer is (C).", {"A", "B", "C", "D"}) == "C"
    assert extract_choice("I think A or B", {"A", "B", "C", "D"}) == "B"  # last valid token heuristic
    assert extract_choice("no option", {"A", "B", "C", "D"}) is None


def test_generation_unscorable_flags():
    bad, reason = is_unscorable_generation({"ok": False, "status": "error", "text": "x"})
    assert bad and "generation_error" in reason
    bad, reason = is_unscorable_generation({"ok": True, "status": "ok", "text": "", "finish_reason": "length"})
    assert bad and reason == "empty_response_truncated"
    bad, reason = is_unscorable_generation({"ok": True, "status": "ok", "text": "", "finish_reason": "stop"})
    assert bad and reason == "empty_response"
    # non-empty but truncated: unscorable to avoid mis-scoring partial answers
    bad, reason = is_unscorable_generation({"ok": True, "status": "ok", "text": "steps... 83", "finish_reason": "length"})
    assert bad and reason == "truncated_response"


# --- GSM8K evaluator fixtures (synthetic responses) ---

def test_gsm8k_correct_incorrect_unscorable():
    ref = {"raw": "calc\n#### 42", "gold": "42"}
    r = gsm8k.evaluate(_cell("Step by step... Final answer: 42", "gsm8k", "math_reasoning", ref))
    assert r.outcome == Outcome.CORRECT and r.score == 1.0 and r.extracted_answer == "42"

    r = gsm8k.evaluate(_cell("I think it is 41", "gsm8k", "math_reasoning", ref))
    assert r.outcome == Outcome.INCORRECT and r.score == 0.0 and r.extracted_answer == "41"

    r = gsm8k.evaluate(_cell("I cannot determine", "gsm8k", "math_reasoning", ref))
    assert r.outcome == Outcome.EXTRACTION_FAILURE and r.score is None and r.reason == "no_numeric_answer_extracted"

    r = gsm8k.evaluate(_cell("", "gsm8k", "math_reasoning", ref, finish_reason="length"))
    assert r.outcome == Outcome.TRUNCATED and r.reason == "empty_response_truncated"

    # non-empty but truncated mid-reasoning must not be scored as incorrect
    r = gsm8k.evaluate(_cell("Step 1... divide by 3", "gsm8k", "math_reasoning", ref, finish_reason="length"))
    assert r.outcome == Outcome.TRUNCATED and r.reason == "truncated_response"


# --- MMLU-Pro / ARC evaluator fixtures (synthetic responses) ---

def test_mmlu_pro_correct_incorrect_unscorable():
    # reference stored as answer label in results schema
    r = mmlu_pro.evaluate(_cell("Reasoning... Final answer: I", "mmlu_pro", "multiple_choice", "I"))
    assert r.outcome == Outcome.CORRECT and r.extracted_answer == "I"

    r = mmlu_pro.evaluate(_cell("I choose A", "mmlu_pro", "multiple_choice", "I"))
    assert r.outcome == Outcome.INCORRECT and r.extracted_answer == "A"

    r = mmlu_pro.evaluate(_cell("not sure", "mmlu_pro", "multiple_choice", "I"))
    assert r.outcome == Outcome.UNSCORABLE and r.reason == "no_choice_extracted"

    r = mmlu_pro.evaluate(_cell("A", "mmlu_pro", "multiple_choice", None))
    assert r.outcome == Outcome.UNSCORABLE and "expected" in r.reason


def test_arc_correct_incorrect_unscorable():
    r = arc_challenge.evaluate(_cell("Answer: C", "arc_challenge", "multiple_choice", "C"))
    assert r.outcome == Outcome.CORRECT

    r = arc_challenge.evaluate(_cell("Answer: B", "arc_challenge", "multiple_choice", "C"))
    assert r.outcome == Outcome.INCORRECT

    r = arc_challenge.evaluate(_cell("maybe", "arc_challenge", "multiple_choice", "C"))
    assert r.outcome == Outcome.UNSCORABLE


# --- IFEval evaluator fixtures (synthetic responses) ---

def test_ifeval_constraints_pass_fail_and_unsupported():
    ref = {
        "instruction_id_list": ["length_constraints:number_words", "detectable_format:number_highlighted_sections"],
        "kwargs": [
            {"relation": "at most", "num_words": 5},
            {"relation": "at least", "num_highlights": 2},
        ],
    }
    # correct: short and has two highlighted sections
    r = ifeval.evaluate(_cell("This is *one* and *two*.", "ifeval", "instruction_following", ref))
    assert r.outcome == Outcome.CORRECT

    # incorrect: too many words
    r = ifeval.evaluate(_cell("This response is definitely *one* and *two* long.", "ifeval", "instruction_following", ref))
    assert r.outcome == Outcome.INCORRECT and r.details.get("failed", 0) >= 1

    # unscorable: all unsupported instructions
    ref_unsup = {"instruction_id_list": ["unknown:thing"], "kwargs": [{}]}
    r = ifeval.evaluate(_cell("text", "ifeval", "instruction_following", ref_unsup))
    assert r.outcome == Outcome.UNSCORABLE and "unsupported" in r.reason

    # unscorable: malformed/misaligned constraints
    r = ifeval.evaluate(_cell("text", "ifeval", "instruction_following", {"instruction_id_list": ["a"]}))
    assert r.outcome == Outcome.UNSCORABLE
