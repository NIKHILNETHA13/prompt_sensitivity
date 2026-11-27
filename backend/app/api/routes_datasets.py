from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from backend.app.research.datasets.registry import list_registry, get_meta
from backend.app.research.datasets.loader import get_info, sample_questions, create_manifest, list_manifests
from backend.app.schemas.datasets import SubsetRequest

router = APIRouter(prefix="/datasets", tags=["datasets"])


@router.get("")
def datasets():
    return {"datasets": list_registry(), "count": len(list_registry())}


@router.get("/manifests")
def manifests(dataset_key: str | None = Query(default=None)):
    return {"manifests": list_manifests(dataset_key)}


@router.get("/{key}")
def dataset_info(key: str, split: str | None = Query(default=None)):
    try:
        return get_info(key, split)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"{type(e).__name__}: {e}")


@router.get("/{key}/sample")
def dataset_sample(
    key: str,
    split: str = Query(default="test"),
    n: int = Query(default=10, ge=1, le=100),
    seed: int = Query(default=42, ge=0),
    offset: int = Query(default=0, ge=0),
):
    try:
        return sample_questions(key, split, n=n, seed=seed, offset=offset)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"{type(e).__name__}: {e}")


@router.post("/{key}/manifest")
def dataset_manifest(key: str, req: SubsetRequest):
    try:
        return create_manifest(key, req.split, n_questions=req.n_questions, seed=req.seed)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"{type(e).__name__}: {e}")
