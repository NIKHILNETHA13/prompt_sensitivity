from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from backend.app.research.llm.adapters import build_adapter

REGISTRY_PATH = Path(__file__).resolve().parents[4] / "configs" / "models_registry.json"


DEFAULT_MODELS = [
    {
        "id": "gemini_flash",
        "provider": "gemini",
        "display_name": "Gemini 2.5 Flash",
        "model": "gemini-2.5-flash",
        "hosting": "hosted",
        "api_base": "https://generativelanguage.googleapis.com/v1beta",
        "api_key_env": "GEMINI_API_KEY",
        "default_params": {"temperature": 0, "max_tokens": 256},
        "enabled": True,
        "free_tier_only": True,
        "notes": "Google AI Studio free tier (verify quota/eligibility). Uses x-goog-api-key header, generateContent endpoint.",
    },
    {
        "id": "groq_gpt_oss_20b",
        "provider": "groq",
        "display_name": "GPT-OSS 20B (Groq)",
        "model": "openai/gpt-oss-20b",
        "hosting": "hosted",
        "api_base": "https://api.groq.com/openai/v1",
        "api_key_env": "GROQ_API_KEY",
        "default_params": {"temperature": 0, "max_tokens": 256},
        "enabled": False,
        "free_tier_only": True,
        "notes": "GroqCloud OpenAI-compatible chat completions. Verify model ID and free-tier availability/limits before use.",
    },
    {
        "id": "groq_qwen3_32b_alt",
        "provider": "groq",
        "display_name": "Qwen3 32B (Groq, alternative)",
        "model": "qwen/qwen3-32b",
        "hosting": "hosted",
        "api_base": "https://api.groq.com/openai/v1",
        "api_key_env": "GROQ_API_KEY",
        "default_params": {"temperature": 0, "max_tokens": 256},
        "enabled": False,
        "free_tier_only": True,
        "notes": "Alternative Groq model (verify exact free-tier ID/availability).",
    },
]


def _ensure_registry() -> None:
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not REGISTRY_PATH.exists():
        REGISTRY_PATH.write_text(json.dumps({"models": DEFAULT_MODELS}, indent=2), encoding="utf-8")


def load_registry() -> dict[str, Any]:
    _ensure_registry()
    return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))


def save_registry(data: dict[str, Any]) -> None:
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    REGISTRY_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")


def list_models() -> list[dict[str, Any]]:
    reg = load_registry()
    out = []
    for m in reg.get("models", []):
        item = dict(m)
        env = m.get("api_key_env")
        if env:
            item["api_key_configured"] = bool(os.getenv(str(env)))
            # gemini alias
            if env == "GEMINI_API_KEY" and not item["api_key_configured"]:
                item["api_key_configured"] = bool(os.getenv("GOOGLE_API_KEY"))
        else:
            # local/no-key providers (e.g. Ollama) are considered configured
            item["api_key_configured"] = True
        item["testable"] = bool(item.get("enabled")) and bool(item["api_key_configured"])
        out.append(item)
    return out


def get_model(model_id: str) -> dict[str, Any]:
    for m in load_registry().get("models", []):
        if m.get("id") == model_id:
            return m
    raise KeyError(f"Model not found: {model_id}")


def upsert_model(cfg: dict[str, Any]) -> dict[str, Any]:
    reg = load_registry()
    models = reg.get("models", [])
    for i, m in enumerate(models):
        if m.get("id") == cfg.get("id"):
            models[i] = cfg
            reg["models"] = models
            save_registry(reg)
            return cfg
    models.append(cfg)
    reg["models"] = models
    save_registry(reg)
    return cfg


def get_adapter(model_id: str):
    cfg = get_model(model_id)
    return build_adapter(cfg)
