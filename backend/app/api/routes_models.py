from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.app.research.llm import registry
from backend.app.schemas.models import ModelConfig, TestRequest

router = APIRouter(prefix="/models", tags=["models"])


@router.get("")
def models():
    return {"models": registry.list_models(), "config_path": str(registry.REGISTRY_PATH)}


@router.post("")
def save_model(cfg: ModelConfig):
    saved = registry.upsert_model(cfg.model_dump())
    return {"saved": True, "model": saved}


@router.post("/{model_id}/test")
def test_model(model_id: str, req: TestRequest):
    try:
        cfg = registry.get_model(model_id)
        adapter = registry.get_adapter(model_id)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    # Real generation request (required for success). Caller must ensure free-tier/keys.
    res = adapter.generate(req.prompt, params=req.params or {})
    env = cfg.get("api_key_env")
    key_configured = True
    if env:
        key_configured = bool(__import__("os").getenv(str(env))) or (env == "GEMINI_API_KEY" and bool(__import__("os").getenv("GOOGLE_API_KEY")))
    return {
        "model_id": model_id,
        "provider": cfg.get("provider"),
        "model": cfg.get("model"),
        "hosting": cfg.get("hosting", "hosted"),
        "api_key_configured": key_configured,
        "result": res.to_dict(),
    }
