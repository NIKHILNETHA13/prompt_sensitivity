from __future__ import annotations

from fastapi import APIRouter

from backend.app.core.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health():
    s = get_settings()
    return {"status": "ok", "app": s.app_name, "env": s.app_env, "stage": "1-2"}


@router.get("/info")
def info():
    s = get_settings()
    return {
        "app": s.app_name,
        "version": "0.2.0",
        "stage": "2 - Dataset Management",
        "frontend": str(s.frontend_dir),
        "modules": {
            "datasets": "active (GSM8K, MMLU-Pro, ARC-Challenge, IFEval)",
            "models": "planned (Stage 3-4)",
            "prompts": "planned (Stage 5)",
            "experiments": "planned (Stage 6)",
            "evaluation": "planned (Stage 7)",
            "analysis": "planned (Stage 8)",
            "database": "planned (Stage 9)",
        },
    }
