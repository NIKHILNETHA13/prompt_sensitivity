from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from backend.app.research.analysis.sensitivity import analyze_run, analysis_dir
import json

router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.get("")
def list_analysis():
    base = analysis_dir()
    out = []
    if base.exists():
        for d in sorted(base.iterdir(), reverse=True):
            if not d.is_dir():
                continue
            meta_p = d / "analysis_meta.json"
            summ_p = d / "analysis_summary.json"
            meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
            summ = json.loads(summ_p.read_text(encoding="utf-8")) if summ_p.exists() else {}
            out.append({"run_id": d.name, "path": str(d), "analysis_meta": meta, "analysis_summary": summ})
    return {"analyses": out}


@router.post("/{run_id}")
def run_analysis(run_id: str, baseline_prompt: str = Query(default="P0_BASE"), force: bool = Query(default=False)):
    try:
        return analyze_run(run_id, baseline_prompt=baseline_prompt, force=force)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"{type(e).__name__}: {e}")


@router.get("/{run_id}")
def get_analysis(run_id: str):
    d = analysis_dir() / run_id
    if not d.exists():
        raise HTTPException(status_code=404, detail=f"Analysis not found for run: {run_id}")
    meta = json.loads((d / "analysis_meta.json").read_text(encoding="utf-8")) if (d / "analysis_meta.json").exists() else {}
    summ = json.loads((d / "analysis_summary.json").read_text(encoding="utf-8")) if (d / "analysis_summary.json").exists() else {}
    details = json.loads((d / "analysis_details.json").read_text(encoding="utf-8")) if (d / "analysis_details.json").exists() else {}
    return {"run_id": run_id, "path": str(d), "analysis_meta": meta, "analysis_summary": summ, "analysis_details": details}
