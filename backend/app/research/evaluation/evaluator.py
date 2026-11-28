from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from backend.app.core.config import get_settings

from . import gsm8k, mmlu_pro, arc_challenge, ifeval


EVALUATORS = {
    "gsm8k": gsm8k.evaluate,
    "mmlu_pro": mmlu_pro.evaluate,
    "arc_challenge": arc_challenge.evaluate,
    "ifeval": ifeval.evaluate,
}

EVALUATOR_VERSION = "v2"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def experiments_dir() -> Path:
    return get_settings().data_dir / "experiments"


def evaluations_dir(version: str = "v1") -> Path:
    if version == "v1":
        d = get_settings().data_dir / "evaluations"
    else:
        d = get_settings().data_dir / f"evaluations_{version}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except Exception:
            continue
    return rows


def read_run(run_id: str) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]], Path]:
    run_dir = experiments_dir() / run_id
    if not run_dir.exists():
        raise FileNotFoundError(f"Run not found: {run_id}")
    meta = json.loads((run_dir / "meta.json").read_text(encoding="utf-8")) if (run_dir / "meta.json").exists() else {}
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8")) if (run_dir / "summary.json").exists() else {}
    rows = read_jsonl(run_dir / "results.jsonl")
    return meta, summary, rows, run_dir


def evaluate_cell(cell: dict[str, Any]) -> dict[str, Any]:
    dataset_key = str(cell.get("dataset_key") or "")
    fn = EVALUATORS.get(dataset_key)
    if fn is None:
        from .base import unscorable_result
        res = unscorable_result(None, cell.get("reference_answer"), f"no_evaluator_for_dataset:{dataset_key}")
    else:
        res = fn(cell)
    out = {
        "run_id": cell.get("run_id"),
        "timestamp_evaluated": _utc_now(),
        "evaluator_version": EVALUATOR_VERSION,
        "dataset_key": cell.get("dataset_key"),
        "task_type": cell.get("task_type"),
        "model_id": cell.get("model_id"),
        "provider": cell.get("provider"),
        "model_name": cell.get("model_name"),
        "prompt_id": cell.get("prompt_id"),
        "prompt_version": cell.get("prompt_version"),
        "question_id": cell.get("question_id"),
        "subset_index": cell.get("subset_index"),
        "source_index": cell.get("source_index"),
        # preserve originals explicitly
        "original_text": cell.get("text"),
        "reference_answer": cell.get("reference_answer"),
        "generation_ok": cell.get("ok"),
        "generation_status": cell.get("status"),
        "finish_reason": cell.get("finish_reason"),
        "evaluation": res.to_dict(),
    }
    return out


def evaluate_run(run_id: str, force: bool = False, version: str = "v2") -> dict[str, Any]:
    meta, run_summary, rows, run_dir = read_run(run_id)
    out_dir = evaluations_dir(version) / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    out_jsonl = out_dir / "evaluation.jsonl"
    out_summary = out_dir / "evaluation_summary.json"
    out_meta = out_dir / "evaluation_meta.json"

    if out_jsonl.exists() and not force:
        # safe rerun: do not overwrite; report existing
        existing = read_jsonl(out_jsonl)
        meta_out = json.loads(out_meta.read_text(encoding="utf-8")) if out_meta.exists() else {}
        summ_out = json.loads(out_summary.read_text(encoding="utf-8")) if out_summary.exists() else {}
        return {"run_id": run_id, "status": "exists", "version": version, "path": str(out_dir), "evaluation_meta": meta_out, "evaluation_summary": summ_out, "rows": len(existing)}

    eval_rows = [evaluate_cell(r) for r in rows]
    with out_jsonl.open("w", encoding="utf-8") as f:
        for r in eval_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # aggregate
    counts = {}
    by_model_prompt = {}
    for r in eval_rows:
        ev = r["evaluation"]
        outcome = ev["outcome"]
        counts[outcome] = counts.get(outcome, 0) + 1
        key = (r.get("model_id"), r.get("prompt_id"))
        by_model_prompt.setdefault(key, {"total": 0})
        by_model_prompt[key]["total"] += 1
        by_model_prompt[key][outcome] = by_model_prompt[key].get(outcome, 0) + 1

    bmp_out = {}
    for (m, p), v in by_model_prompt.items():
        scored = v.get("CORRECT", 0) + v.get("INCORRECT", 0)
        acc = (v.get("CORRECT", 0) / scored) if scored else None
        bmp_out.setdefault(m, {})[p] = {**v, "scored": scored, "accuracy": acc}

    # Compute additional metrics
    total = len(eval_rows)
    scorable = sum(1 for r in eval_rows if r["evaluation"]["outcome"] in ("CORRECT", "INCORRECT"))
    correct = sum(1 for r in eval_rows if r["evaluation"]["outcome"] == "CORRECT")
    incorrect = sum(1 for r in eval_rows if r["evaluation"]["outcome"] == "INCORRECT")
    extraction_failures = sum(1 for r in eval_rows if r["evaluation"]["outcome"] == "EXTRACTION_FAILURE")
    ambiguous = sum(1 for r in eval_rows if r["evaluation"]["outcome"] == "AMBIGUOUS")
    truncated = sum(1 for r in eval_rows if r["evaluation"]["outcome"] == "TRUNCATED")
    empty = sum(1 for r in eval_rows if r["evaluation"]["outcome"] == "EMPTY_RESPONSE")
    provider_errors = sum(1 for r in eval_rows if r["evaluation"]["outcome"] == "PROVIDER_ERROR")
    unscorable = sum(1 for r in eval_rows if r["evaluation"]["outcome"] == "UNSCORABLE")

    summary = {
        "run_id": run_id,
        "evaluated_at": _utc_now(),
        "evaluator_version": EVALUATOR_VERSION,
        "source_results": str(run_dir / "results.jsonl"),
        "rows": len(eval_rows),
        "counts": counts,
        "metrics": {
            "total_expected": total,
            "received": total,
            "correct": correct,
            "incorrect": incorrect,
            "extraction_failures": extraction_failures,
            "ambiguous": ambiguous,
            "truncated": truncated,
            "empty_responses": empty,
            "provider_errors": provider_errors,
            "unscorable": unscorable,
            "scorable": scorable,
            "scorable_accuracy": (correct / scorable) if scorable else None,
            "scorable_coverage": (scorable / total) if total else None,
            "end_to_end_accuracy": (correct / total) if total else None,
        },
        "by_model_prompt": bmp_out,
        "run_status_at_evaluation": meta.get("status"),
        "note": "Evaluation saved separately from raw responses. Originals preserved in evaluation rows and source results.jsonl untouched.",
    }
    emeta = {
        "run_id": run_id,
        "created_at": _utc_now(),
        "evaluator_version": EVALUATOR_VERSION,
        "dataset_key": meta.get("dataset_key"),
        "manifest_id": meta.get("manifest_id"),
        "source_run_dir": str(run_dir),
        "rows_evaluated": len(eval_rows),
    }
    out_summary.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    out_meta.write_text(json.dumps(emeta, indent=2), encoding="utf-8")
    return {"run_id": run_id, "status": "created", "version": version, "path": str(out_dir), "evaluation_meta": emeta, "evaluation_summary": summary, "rows": len(eval_rows)}
