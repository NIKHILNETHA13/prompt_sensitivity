from __future__ import annotations

import os
import time
from typing import Any

import httpx

from backend.app.research.llm.base import LLMResponse


def _merge(defaults: dict[str, Any] | None, overrides: dict[str, Any] | None) -> dict[str, Any]:
    out = dict(defaults or {})
    if overrides:
        out.update({k: v for k, v in overrides.items() if v is not None})
    return out


def _classify(status: int) -> str:
    if status == 401:
        return "Authentication failure (401). Check API key/credentials."
    if status == 403:
        return "Permission/access denied (403). Key may lack access or plan restrictions."
    if status == 404:
        return "Model or endpoint not found (404). Verify api_base and model ID."
    if status == 429:
        return "Rate limit or quota exceeded (429). Free-tier quota may be exhausted; requests stopped."
    if 500 <= status <= 599:
        return f"Provider/server error ({status})."
    return f"HTTP error ({status})."


def _provider_message(data: Any) -> str:
    if not isinstance(data, dict):
        return str(data)[:500]
    err = data.get("error")
    if isinstance(err, dict):
        msg = err.get("message") or err.get("status") or err.get("type") or err
        return str(msg)[:500]
    if isinstance(err, str):
        return err[:500]
    return str(data)[:500]


class HTTPAdapterBase:
    provider: str = "unknown"
    hosting: str = "hosted"

    def __init__(self, cfg: dict[str, Any]):
        self.cfg = cfg
        self.model_id = str(cfg.get("id", "unknown"))
        self.model = str(cfg.get("model", ""))
        self.api_base = str(cfg.get("api_base") or "").rstrip("/")
        self.api_key_env = cfg.get("api_key_env")
        self.timeout = int(cfg.get("timeout_seconds", 60))
        self.max_retries = min(int(cfg.get("max_retries", 2)), 2)
        self.defaults = cfg.get("default_params", {}) or {}

    def _key(self) -> str | None:
        env = self.api_key_env
        if env:
            v = os.getenv(str(env))
            if v and str(v).strip():
                return str(v).strip()
            if str(env) == "GEMINI_API_KEY":
                v = os.getenv("GOOGLE_API_KEY")
                if v and str(v).strip():
                    return str(v).strip()
        return None

    def _res(self, ok: bool, text: str = "", latency_ms: float | None = None, usage=None, finish_reason=None, status_code=None, raw=None, error=None):
        return LLMResponse(ok=ok, text=text, provider=self.provider, model=self.model, model_id=self.model_id,
                           hosting=self.hosting, latency_ms=latency_ms, usage=usage, finish_reason=finish_reason,
                           status_code=status_code, raw=raw, error=error)

    def generate(self, prompt: str, params: dict[str, Any] | None = None) -> LLMResponse:
        raise NotImplementedError


class OpenAICompatibleAdapter(HTTPAdapterBase):
    provider = "openai_compatible"
    hosting = "hosted"

    def __init__(self, cfg: dict[str, Any]):
        super().__init__(cfg)
        # preserve declared provider label (e.g. groq, ollama) for reporting
        self.provider = str(cfg.get("provider") or "openai_compatible")
        self.hosting = str(cfg.get("hosting") or "hosted")

    def generate(self, prompt: str, params: dict[str, Any] | None = None) -> LLMResponse:
        key = self._key()
        if self.api_key_env and not key:
            return self._res(False, error=f"Missing API key (set env {self.api_key_env})")
        base = self.api_base or "https://api.openai.com/v1"
        url = f"{base}/chat/completions"
        p = _merge(self.defaults, params)
        body: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": p.get("temperature", 0),
        }
        if "max_tokens" in p and p["max_tokens"] is not None:
            body["max_tokens"] = int(p["max_tokens"])
        if "top_p" in p and p["top_p"] is not None:
            body["top_p"] = p["top_p"]
        headers = {"Content-Type": "application/json"}
        if key:
            headers["Authorization"] = f"Bearer {key}"
        last_err = None
        for attempt in range(self.max_retries + 1):
            t0 = time.perf_counter()
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(url, headers=headers, json=body)
                latency = round((time.perf_counter() - t0) * 1000, 3)
                try:
                    data = resp.json() if resp.content else {}
                except Exception:
                    data = {"raw_text": (resp.text or "")[:500]}
                if resp.status_code >= 400:
                    cls = _classify(resp.status_code)
                    msg = _provider_message(data)
                    last_err = f"{cls} {msg}".strip()
                    # retry only transient server errors once; never endlessly retry; never auto-retry 429 as success path
                    if resp.status_code in (500, 502, 503, 504) and attempt < min(self.max_retries, 1):
                        time.sleep(1 + attempt)
                        continue
                    return self._res(False, latency_ms=latency, status_code=resp.status_code, error=last_err, raw={"status": resp.status_code, "provider_message": msg})
                choice = (data.get("choices") or [{}])[0]
                text = ((choice.get("message") or {}).get("content")) or ""
                return self._res(True, text=text, latency_ms=latency, usage=data.get("usage"),
                                 finish_reason=choice.get("finish_reason"), status_code=resp.status_code,
                                 raw={"id": data.get("id"), "model": data.get("model"), "usage": data.get("usage")})
            except httpx.TimeoutException as e:
                latency = round((time.perf_counter() - t0) * 1000, 3)
                last_err = f"Network timeout: {e}"
                if attempt < min(self.max_retries, 1):
                    time.sleep(1 + attempt); continue
                return self._res(False, latency_ms=latency, error=last_err)
            except Exception as e:
                latency = round((time.perf_counter() - t0) * 1000, 3)
                last_err = f"Network/request error: {type(e).__name__}: {e}"
                if attempt < min(self.max_retries, 1):
                    time.sleep(1 + attempt); continue
                return self._res(False, latency_ms=latency, error=last_err)
        return self._res(False, error=last_err or "Unknown error")


class GeminiAdapter(HTTPAdapterBase):
    provider = "gemini"
    hosting = "hosted"

    def generate(self, prompt: str, params: dict[str, Any] | None = None) -> LLMResponse:
        key = self._key()
        if not key:
            return self._res(False, error=f"Missing API key (set env {self.api_key_env or 'GEMINI_API_KEY'})")
        base = self.api_base or "https://generativelanguage.googleapis.com/v1beta"
        model = self.model
        model_path = model if model.startswith("models/") else f"models/{model}"
        url = f"{base}/{model_path}:generateContent"
        p = _merge(self.defaults, params)
        gen_cfg: dict[str, Any] = {"temperature": p.get("temperature", 0)}
        if "max_tokens" in p and p["max_tokens"] is not None:
            gen_cfg["maxOutputTokens"] = int(p["max_tokens"])
        if "top_p" in p and p["top_p"] is not None:
            gen_cfg["topP"] = p["top_p"]
        body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": gen_cfg}
        headers = {"x-goog-api-key": key, "Content-Type": "application/json"}
        last_err = None
        for attempt in range(self.max_retries + 1):
            t0 = time.perf_counter()
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(url, headers=headers, json=body)
                latency = round((time.perf_counter() - t0) * 1000, 3)
                try:
                    data = resp.json() if resp.content else {}
                except Exception:
                    data = {"raw_text": (resp.text or "")[:500]}
                if resp.status_code >= 400:
                    cls = _classify(resp.status_code)
                    msg = _provider_message(data)
                    last_err = f"{cls} {msg}".strip()
                    if resp.status_code in (500, 502, 503, 504) and attempt < min(self.max_retries, 1):
                        time.sleep(1 + attempt); continue
                    return self._res(False, latency_ms=latency, status_code=resp.status_code, error=last_err, raw={"status": resp.status_code, "provider_message": msg})
                cands = data.get("candidates") or []
                text = ""
                finish = None
                if cands:
                    parts = (((cands[0].get("content") or {}).get("parts")) or [])
                    text = "".join(part.get("text", "") for part in parts if isinstance(part, dict))
                    finish = cands[0].get("finishReason")
                usage = data.get("usageMetadata")
                return self._res(True, text=text, latency_ms=latency, usage=usage, finish_reason=finish,
                                 status_code=resp.status_code, raw={"modelVersion": data.get("modelVersion"), "usageMetadata": usage})
            except httpx.TimeoutException as e:
                latency = round((time.perf_counter() - t0) * 1000, 3)
                last_err = f"Network timeout: {e}"
                if attempt < min(self.max_retries, 1):
                    time.sleep(1 + attempt); continue
                return self._res(False, latency_ms=latency, error=last_err)
            except Exception as e:
                latency = round((time.perf_counter() - t0) * 1000, 3)
                last_err = f"Network/request error: {type(e).__name__}: {e}"
                if attempt < min(self.max_retries, 1):
                    time.sleep(1 + attempt); continue
                return self._res(False, latency_ms=latency, error=last_err)
        return self._res(False, error=last_err or "Unknown error")


def build_adapter(cfg: dict[str, Any]):
    provider = str(cfg.get("provider") or "").lower()
    adapter = str(cfg.get("adapter") or "").lower()
    hosting = str(cfg.get("hosting") or "").lower()
    if provider == "gemini" or adapter == "gemini":
        return GeminiAdapter(cfg)
    # OpenAI-compatible chat completions (Groq, Ollama local, other hosted open-weight endpoints)
    if provider in ("groq", "openai_compatible", "openai-compatible", "hosted_openai", "hosted", "open-weight", "ollama", "local") or adapter == "openai_compatible" or hosting == "local":
        return OpenAICompatibleAdapter(cfg)
    raise ValueError(f"Unsupported provider/adapter: {provider or adapter}")
