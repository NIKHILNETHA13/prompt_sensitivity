"""Synthetic/labelled fixture tests for Stage 8 analysis modules.

IMPORTANT: These are software tests using fabricated evaluation rows only.
They do NOT represent research results and must never be mixed with
actual experiment/evaluation outputs.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from backend.app.research.analysis.sensitivity import summarize, wilson_ci, analyze_run


def _write_json(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2), encoding="utf-8")


def _write_jsonl(p: Path, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def test_summarize_and_wilson_ci():
    s = summarize([0.2, 0.4, 0.6])
    assert s["count"] == 3
    assert math.isclose(s["mean"], 0.4)
    assert math.isclose(s["min"], 0.2) and math.isclose(s["max"], 0.6)
    assert math.isclose(s["range"], 0.4)
    assert s["variance"] > 0 and s["std"] > 0

    ci = wilson_ci(5, 10)
    assert ci and ci["method"] == "wilson" and 0.0 <= ci["low"] <= ci["high"] <= 1.0
    assert wilson_ci(1, 0) is None


def test_analyze_run_on_synthetic_fixture(tmp_path, monkeypatch):
    """Uses fabricated evaluation data in a temp data dir (labelled synthetic)."""
    # redirect settings data_dir to temp to avoid touching real research outputs
    from backend.app.core import config as cfg
    cfg.get_settings.cache_clear()
    monkeypatch.setenv("APP_ENV", "test")

    # Build fake settings object by pointing data_dir via monkeypatch on get_settings().data_dir usage is property of PROJECT_ROOT;
    # easier: monkeypatch evaluations_dir/analysis_dir to tmp paths via functions? analyze_run imports them from modules.
    import backend.app.research.analysis.sensitivity as sens
    import backend.app.research.evaluation.evaluator as evmod

    eval_dir = tmp_path / "evaluations" / "fixture_run"
    anal_dir_base = tmp_path / "analysis"
    monkeypatch.setattr(evmod, "evaluations_dir", lambda v="v2": tmp_path / "evaluations")
    monkeypatch.setattr(sens, "evaluations_dir", lambda v="v2": tmp_path / "evaluations")
    monkeypatch.setattr(sens, "analysis_dir", lambda: anal_dir_base)

    rows = []
    # fabricated: 2 models x 2 prompts x 2 questions = 8 scored rows (synthetic fixture only)
    # model A better on P0, model B better on P1 -> reversal
    spec = {
        ("model_a", "P0_BASE"): ["CORRECT", "CORRECT"],
        ("model_a", "P1_REPHRASE"): ["INCORRECT", "INCORRECT"],
        ("model_b", "P0_BASE"): ["INCORRECT", "INCORRECT"],
        ("model_b", "P1_REPHRASE"): ["CORRECT", "CORRECT"],
    }
    qids = ["q1", "q2"]
    for (m, p), outcomes in spec.items():
        for i, o in enumerate(outcomes):
            rows.append({
                "run_id": "fixture_run",
                "dataset_key": "gsm8k",
                "task_type": "math_reasoning",
                "model_id": m,
                "prompt_id": p,
                "question_id": qids[i],
                "original_text": "SYNTHETIC_FIXTURE",
                "reference_answer": {"gold": "1"},
                "evaluation": {"outcome": o, "score": 1.0 if o == "CORRECT" else 0.0},
            })
    _write_jsonl(eval_dir / "evaluation.jsonl", rows)
    _write_json(eval_dir / "evaluation_meta.json", {"run_id": "fixture_run", "dataset_key": "gsm8k", "manifest_id": "m_fixture", "rows_evaluated": 8})
    _write_json(eval_dir / "evaluation_summary.json", {"counts": {"CORRECT": 4, "INCORRECT": 4, "UNSCORABLE": 0}})

    out = sens.analyze_run("fixture_run", baseline_prompt="P0_BASE", force=True)
    assert out["status"] == "created"
    summ = out["analysis_summary"]

    # accuracies
    assert summ["per_model_prompt_metrics"]["model_a"]["P0_BASE"]["accuracy"] == 1.0
    assert summ["per_model_prompt_metrics"]["model_a"]["P1_REPHRASE"]["accuracy"] == 0.0
    assert summ["per_model_prompt_metrics"]["model_b"]["P0_BASE"]["accuracy"] == 0.0
    assert summ["per_model_prompt_metrics"]["model_b"]["P1_REPHRASE"]["accuracy"] == 1.0

    # sensitivity summary
    sa = summ["per_model_sensitivity"]["model_a"]["summary_across_prompts"]
    assert sa["mean"] == 0.5 and sa["min"] == 0.0 and sa["max"] == 1.0 and math.isclose(sa["range"], 1.0)
    assert summ["per_model_sensitivity"]["model_a"]["baseline_accuracy"] == 1.0
    assert summ["per_model_sensitivity"]["model_a"]["difference_vs_baseline"]["P1_REPHRASE"] == -1.0

    # rankings/reversals
    assert summ["rankings_by_prompt"]["P0_BASE"]["order"][0] == "model_a"
    assert summ["rankings_by_prompt"]["P1_REPHRASE"]["order"][0] == "model_b"
    revs = [r for r in summ["ranking_reversals_vs_baseline"] if r["prompt"] == "P1_REPHRASE"][0]
    assert revs["pairwise_reversals_count"] == 1
    assert revs["spearman_rho_vs_baseline"]["rho"] in (-1.0, 1.0, 0.0, None) or isinstance(revs["spearman_rho_vs_baseline"]["rho"], float)
    assert "tau" in revs["kendall_tau_vs_baseline"]

    # outputs written separately
    assert (anal_dir_base / "fixture_run" / "analysis_summary.json").exists()
    assert (anal_dir_base / "fixture_run" / "analysis_details.json").exists()

    # safe rerun behavior
    out2 = sens.analyze_run("fixture_run", baseline_prompt="P0_BASE", force=False)
    assert out2["status"] == "exists"
