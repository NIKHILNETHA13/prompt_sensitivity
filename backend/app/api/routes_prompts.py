from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.app.research.prompts.registry import list_prompts

router = APIRouter(prefix="/prompts", tags=["prompts"])


@router.get("")
def prompts():
    items = list_prompts()
    return {"prompts": items, "count": len(items)}
