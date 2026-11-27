from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.app.research.experiments.runner import list_runs, get_run, run_experiment, start_experiment_background
from backend.app.schemas.experiments import ExperimentRunRequest

router = APIRouter(prefix="/experiments", tags=["experiments"])


@router.get("")
def experiments():
    return {"runs": list_runs()}


@router.get("/{run_id}")
def experiment_detail(run_id: str):
    try:
        return get_run(run_id)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/run")
def experiment_run(req: ExperimentRunRequest):
    """Start experiment in background (non-blocking) so API/UI stays responsive.
    Progress is persisted incrementally; poll GET /api/experiments/{run_id}.
    """
    try:
        return start_experiment_background(
            manifest_id=req.manifest_id,
            model_ids=req.model_ids,
            prompt_ids=req.prompt_ids,
            params=req.params or None,
            run_id=req.run_id,
            resume=req.resume,
            max_retries=max(0, min(int(req.max_retries), 2)),
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"{type(e).__name__}: {e}")
