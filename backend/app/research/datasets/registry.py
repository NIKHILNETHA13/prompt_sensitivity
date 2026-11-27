"""Dataset registry: metadata, provenance, schema/answer format expectations.
Sources are Hugging Face datasets (public). Verify license/terms before use.
Download sizes are approximate (HF cache; first load downloads data).
"""
from __future__ import annotations

DATASETS = {
    "gsm8k": {
        "key": "gsm8k",
        "name": "GSM8K",
        "source": "Hugging Face",
        "hf_path": "openai/gsm8k",
        "hf_config": "main",
        "description": "Grade school math word problems requiring multi-step reasoning.",
        "task_type": "math_reasoning",
        "answer_format": "final numeric answer (extract after #### in reference; model output parsed for number)",
        "evaluation": "Normalize and exact-match final numerical answer vs reference.",
        "available_splits": ["train", "test"],
        "default_split": "test",
        "id_field": None,  # generated from split+index
        "question_field": "question",
        "answer_field": "answer",
        "required_fields": ["question", "answer"],
        "approx_download": "~5-10 MB (cached Arrow/parquet)",
        "license_note": "MIT (per dataset card; verify before use)",
        "version_note": "HF dataset revision tracked at load time when available.",
    },
    "mmlu_pro": {
        "key": "mmlu_pro",
        "name": "MMLU-Pro",
        "source": "Hugging Face",
        "hf_path": "TIGER-Lab/MMLU-Pro",
        "hf_config": None,
        "description": "Robust multi-task multiple-choice benchmark (10 options) for knowledge and reasoning.",
        "task_type": "multiple_choice",
        "answer_format": "single option label/index (A-J / 0-9 depending on representation)",
        "evaluation": "Extract selected option and compare to correct option/answer index.",
        "available_splits": ["test", "validation"],
        "default_split": "test",
        "id_field": "question_id",
        "question_field": "question",
        "answer_field": "answer",  # often letter or index; recorded as-is
        "required_fields": ["question", "options", "answer"],
        "approx_download": "~30-60 MB (cached)",
        "license_note": "Check dataset card/license before use",
        "version_note": "HF dataset revision tracked at load time when available.",
    },
    "arc_challenge": {
        "key": "arc_challenge",
        "name": "ARC-Challenge",
        "source": "Hugging Face",
        "hf_path": "allenai/ai2_arc",
        "hf_config": "ARC-Challenge",
        "description": "Grade-school science multiple-choice questions (challenge set).",
        "task_type": "multiple_choice",
        "answer_format": "option label/key (e.g. A/B/C/D) matched to choices",
        "evaluation": "Extract selected option and compare to ground-truth answerKey.",
        "available_splits": ["train", "validation", "test"],
        "default_split": "test",
        "id_field": "id",
        "question_field": "question",
        "answer_field": "answerKey",
        "required_fields": ["question", "choices", "answerKey"],
        "approx_download": "~1-5 MB (cached)",
        "license_note": "CC BY-SA 4.0 (per dataset card; verify before use)",
        "version_note": "HF dataset revision tracked at load time when available.",
    },
    "ifeval": {
        "key": "ifeval",
        "name": "IFEval",
        "source": "Hugging Face",
        "hf_path": "google/IFEval",
        "hf_config": None,
        "description": "Instruction-following evaluation with verifiable constraints.",
        "task_type": "instruction_following",
        "answer_format": "free-form response satisfying specified instruction constraints",
        "evaluation": "Programmatic constraint checks (strict/loose as applicable); per-constraint pass/fail + overall.",
        "available_splits": ["train"],
        "default_split": "train",
        "id_field": "key",
        "question_field": "prompt",
        "answer_field": None,  # constraint-based (instruction_id_list, kwargs)
        "required_fields": ["prompt", "instruction_id_list", "kwargs"],
        "approx_download": "~1 MB (cached)",
        "license_note": "Apache-2.0 (per dataset card; verify before use)",
        "version_note": "HF dataset revision tracked at load time when available.",
    },
}


def list_registry() -> list[dict]:
    out = []
    for v in DATASETS.values():
        item = {k: val for k, val in v.items() if k not in {"required_fields", "id_field", "question_field", "answer_field"}}
        out.append(item)
    return out


def get_meta(key: str) -> dict:
    if key not in DATASETS:
        raise KeyError(f"Unknown dataset '{key}'")
    return DATASETS[key]
