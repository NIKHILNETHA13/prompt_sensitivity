from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from backend.app.core.config import get_settings
from backend.app.research.evaluation.evaluator import evaluate_run, evaluations_dir, read_jsonl

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


def _load_questions(run_id: str) -> dict[tuple[str, str, str], str]:
    """Map (model_id,prompt_id,question_id) -> question text from experiment results."""
    p = get_settings().data_dir / "experiments" / run_id / "results.jsonl"
    out: dict[tuple[str, str, str], str] = {}
    if not p.exists():
        return out
    try:
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            k = (str(r.get("model_id")), str(r.get("prompt_id")), str(r.get("question_id")))
            if k not in out and r.get("question") is not None:
                out[k] = str(r.get("question"))
    except Exception:
        return out
    return out


@router.get("")
def list_evaluations():
    base = evaluations_dir()
    out = []
    if base.exists():
        for d in sorted(base.iterdir(), reverse=True):
            if not d.is_dir():
                continue
            meta_p = d / "evaluation_meta.json"
            summ_p = d / "evaluation_summary.json"
            meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
            summ = json.loads(summ_p.read_text(encoding="utf-8")) if summ_p.exists() else {}
            out.append({"run_id": d.name, "path": str(d), "evaluation_meta": meta, "evaluation_summary": summ})
    return {"evaluations": out}


@router.post("/{run_id}")
def run_evaluation(run_id: str, force: bool = Query(default=False)):
    try:
        return evaluate_run(run_id, force=force)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"{type(e).__name__}: {e}")


@router.get("/{run_id}")
def get_evaluation(run_id: str):
    d = evaluations_dir() / run_id
    if not d.exists():
        raise HTTPException(status_code=404, detail=f"Evaluation not found for run: {run_id}")
    meta = json.loads((d / "evaluation_meta.json").read_text(encoding="utf-8")) if (d / "evaluation_meta.json").exists() else {}
    summ = json.loads((d / "evaluation_summary.json").read_text(encoding="utf-8")) if (d / "evaluation_summary.json").exists() else {}
    rows = read_jsonl(d / "evaluation.jsonl")
    return {"run_id": run_id, "path": str(d), "evaluation_meta": meta, "evaluation_summary": summ, "rows": len(rows), "preview": rows[:20]}


@router.get("/{run_id}/rows")
def get_evaluation_rows(
    run_id: str,
    outcome: str | None = Query(default=None, description="CORRECT, INCORRECT, or UNSCORABLE"),
    model_id: str | None = Query(default=None),
    prompt_id: str | None = Query(default=None),
    question_id: str | None = Query(default=None),
    q: str | None = Query(default=None, description="Search question/text/id"),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=200, ge=1, le=1000),
):
    d = evaluations_dir() / run_id
    if not d.exists():
        raise HTTPException(status_code=404, detail=f"Evaluation not found for run: {run_id}")
    rows = read_jsonl(d / "evaluation.jsonl")
    qmap = _load_questions(run_id)
    ql = (q or "").strip().lower()

    filtered: list[dict[str, Any]] = []
    counts = {"CORRECT": 0, "INCORRECT": 0, "UNSCORABLE": 0}
    by_model_prompt: dict[str, dict[str, dict[str, int]]] = {}
    questions: dict[str, dict[str, Any]] = {}
    models_set = set()
    prompts_set = set()

    for r in rows:
        ev = r.get("evaluation") or {}
        oc = str(ev.get("outcome") or "UNSCORABLE")
        counts[oc] = counts.get(oc, 0) + 1
        mid = str(r.get("model_id") or "")
        pid = str(r.get("prompt_id") or "")
        qid = str(r.get("question_id") or "")
        models_set.add(mid); prompts_set.add(pid)
        bmp = by_model_prompt.setdefault(mid, {}).setdefault(pid, {"CORRECT": 0, "INCORRECT": 0, "UNSCORABLE": 0, "total": 0})
        bmp[oc] = bmp.get(oc, 0) + 1
        bmp["total"] = bmp.get("total", 0) + 1

        question_text = qmap.get((mid, pid, qid)) or ""
        if qid not in questions:
            questions[qid] = {"question_id": qid, "subset_index": r.get("subset_index"), "question": question_text}

        # filters
        if outcome and oc != outcome:
            continue
        if model_id and mid != model_id:
            continue
        if prompt_id and pid != prompt_id:
            continue
        if question_id and qid != question_id:
            continue
        if ql:
            hay = " ".join([
                qid, str(r.get("subset_index") or ""), mid, pid, question_text,
                str(r.get("original_text") or ""), str(ev.get("extracted_answer") or ""), str(ev.get("expected_answer") or ""), str(ev.get("reason") or "")
            ]).lower()
            if ql not in hay:
                continue

        filtered.append({
            "model_id": mid,
            "prompt_id": pid,
            "question_id": qid,
            "subset_index": r.get("subset_index"),
            "question": question_text,
            "original_text": r.get("original_text"),
            "reference_answer": r.get("reference_answer"),
            "generation_ok": r.get("generation_ok"),
            "finish_reason": r.get("finish_reason"),
            "evaluation": ev,
        })

    # sort for readability: question then model/prompt
    filtered.sort(key=lambda x: (int(x.get("subset_index") or 0), str(x.get("question_id")), str(x.get("model_id")), str(x.get("prompt_id"))))
    total_filtered = len(filtered)
    page = filtered[offset: offset + limit]

    # question summary: per question how many correct/incorrect/unscorable across cells
    qsum: dict[str, Any] = {}
    for r in rows:
        ev = r.get("evaluation") or {}; oc = str(ev.get("outcome") or "UNSCORABLE")
        qid = str(r.get("question_id") or ""); mid = str(r.get("model_id") or ""); pid = str(r.get("prompt_id") or "")
        qs = qsum.setdefault(qid, {"question_id": qid, "subset_index": r.get("subset_index"), "question": (qmap.get((mid,pid,qid)) or ""), "CORRECT": 0, "INCORRECT": 0, "UNSCORABLE": 0, "total": 0})
        if not qs.get("question"):
            qs["question"] = qmap.get((mid,pid,qid)) or ""
        qs[oc] = qs.get(oc, 0) + 1
        qs["total"] = qs.get("total", 0) + 1
    qsum_list = sorted(qsum.values(), key=lambda x: (-(x.get("INCORRECT",0)+x.get("UNSCORABLE",0)), int(x.get("subset_index") or 0)))

    return {
        "run_id": run_id,
        "counts": counts,
        "total_rows": len(rows),
        "filtered_rows": total_filtered,
        "offset": offset,
        "limit": limit,
        "models": sorted(models_set),
        "prompts": sorted(prompts_set),
        "by_model_prompt": by_model_prompt,
        "question_summary": qsum_list,
        "rows": page,
    }
