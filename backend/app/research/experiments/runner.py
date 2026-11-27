from __future__ import annotations

import hashlib
import json
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.app.core.config import get_settings
from backend.app.research.llm import registry as model_registry
from backend.app.research.prompts.registry import PROMPTS, get_prompt

PROJECT_ROOT = Path(__file__).resolve().parents[4]
MANIFESTS_DIR = get_settings().data_dir / "manifests"
EXPERIMENTS_DIR = PROJECT_ROOT / "data" / "experiments"
EXPERIMENTS_DIR.mkdir(parents=True, exist_ok=True)

_LOCK = threading.Lock()
_BG_THREADS: dict[str, threading.Thread] = {}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _load_manifest(manifest_id: str) -> tuple[dict[str, Any], Path]:
    path = MANIFESTS_DIR / f"{manifest_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"Manifest not found: {manifest_id}")
    return json.loads(path.read_text(encoding="utf-8")), path


def _run_id(manifest_id: str, model_ids: list[str], prompt_ids: list[str]) -> str:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    h = hashlib.sha1("|".join([manifest_id] + sorted(model_ids) + sorted(prompt_ids)).encode()).hexdigest()[:12]
    return f"run_{ts}_{h}"


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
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


def _completed_keys(rows: list[dict[str, Any]]) -> set[tuple[str, str, str]]:
    done = set()
    for r in rows:
        if r.get("status") in ("ok", "error"):
            done.add((str(r.get("model_id")), str(r.get("prompt_id")), str(r.get("question_id"))))
    return done


def list_runs() -> list[dict[str, Any]]:
    runs = []
    if not EXPERIMENTS_DIR.exists():
        return runs
    for d in sorted(EXPERIMENTS_DIR.iterdir(), reverse=True):
        if not d.is_dir():
            continue
        meta_p = d / "meta.json"
        summ_p = d / "summary.json"
        meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
        summ = json.loads(summ_p.read_text(encoding="utf-8")) if summ_p.exists() else {}
        bg = _BG_THREADS.get(d.name)
        if bg and bg.is_alive() and meta.get("status") == "running":
            meta = {**meta, "thread_alive": True}
        runs.append({"run_id": d.name, "path": str(d), "meta": meta, "summary": summ})
    return runs


def get_run(run_id: str) -> dict[str, Any]:
    d = EXPERIMENTS_DIR / run_id
    if not d.exists():
        raise FileNotFoundError(f"Run not found: {run_id}")
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8")) if (d / "meta.json").exists() else {}
    summ = json.loads((d / "summary.json").read_text(encoding="utf-8")) if (d / "summary.json").exists() else {}
    bg = _BG_THREADS.get(run_id)
    if bg and bg.is_alive() and meta.get("status") == "running":
        meta = {**meta, "thread_alive": True}
    rows = _read_jsonl(d / "results.jsonl")
    return {"run_id": run_id, "path": str(d), "meta": meta, "summary": summ, "results_count": len(rows), "results_preview": rows[:20], "results_tail": rows[-20:]}


def _write_summary(run_dir: Path, meta: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(rows)
    ok = sum(1 for r in rows if r.get("status") == "ok" and r.get("ok") is True)
    err = sum(1 for r in rows if r.get("status") == "error" or r.get("ok") is False)
    by_model: dict[str, Any] = {}
    for r in rows:
        m = str(r.get("model_id"))
        by_model.setdefault(m, {"total": 0, "ok": 0, "error": 0, "avg_latency_ms": None, "_lat": []})
        by_model[m]["total"] += 1
        if r.get("ok"):
            by_model[m]["ok"] += 1
        else:
            by_model[m]["error"] += 1
        if r.get("latency_ms") is not None:
            try:
                by_model[m]["_lat"].append(float(r["latency_ms"]))
            except Exception:
                pass
    for m, v in by_model.items():
        lat = v.pop("_lat")
        v["avg_latency_ms"] = round(sum(lat) / len(lat), 3) if lat else None
    planned = meta.get("planned_cells")
    summary = {
        "updated_at": _utc_now(),
        "planned_cells": planned,
        "completed_cells": total,
        "ok": ok,
        "errors": err,
        "pending": (planned - total) if isinstance(planned, int) else None,
        "by_model": by_model,
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def _prepare_experiment(
    manifest_id: str,
    model_ids: list[str],
    prompt_ids: list[str] | None = None,
    params: dict[str, Any] | None = None,
    run_id: str | None = None,
    resume: bool = True,
) -> dict[str, Any]:
    manifest, manifest_path = _load_manifest(manifest_id)
    items = manifest.get("items") or []
    if not items:
        raise ValueError("Manifest has no items")

    available = {m["id"]: m for m in model_registry.list_models()}
    missing = [m for m in model_ids if m not in available]
    if missing:
        raise ValueError(f"Unknown model_ids: {missing}")
    bad = [m for m in model_ids if not available[m].get("enabled")]
    if bad:
        raise ValueError(f"Models not enabled: {bad}")
    not_ready = [m for m in model_ids if not available[m].get("api_key_configured")]
    if not_ready:
        raise ValueError(f"Models not configured (missing key/service): {not_ready}")

    prompt_ids = prompt_ids or [p.id for p in PROMPTS]
    for pid in prompt_ids:
        get_prompt(pid)

    gen_params = {"temperature": 0, "top_p": 1, "max_tokens": 256}
    if params:
        gen_params.update({k: v for k, v in params.items() if v is not None})

    rid = run_id or _run_id(manifest_id, model_ids, prompt_ids)
    run_dir = EXPERIMENTS_DIR / rid
    run_dir.mkdir(parents=True, exist_ok=True)
    results_path = run_dir / "results.jsonl"
    meta_path = run_dir / "meta.json"

    existing_rows = _read_jsonl(results_path) if resume else []
    done = _completed_keys(existing_rows) if resume else set()

    planned_cells = len(items) * len(model_ids) * len(prompt_ids)
    meta = {
        "run_id": rid,
        "created_at": _utc_now() if not meta_path.exists() else (json.loads(meta_path.read_text(encoding="utf-8")).get("created_at") or _utc_now()),
        "updated_at": _utc_now(),
        "status": "running",
        "manifest_id": manifest_id,
        "manifest_path": str(manifest_path),
        "dataset_key": manifest.get("dataset_key"),
        "dataset_name": manifest.get("dataset_name"),
        "split": manifest.get("split"),
        "task_type": manifest.get("task_type"),
        "n_questions": len(items),
        "model_ids": model_ids,
        "prompt_ids": prompt_ids,
        "prompt_versions": {pid: get_prompt(pid).version for pid in prompt_ids},
        "generation_params": gen_params,
        "planned_cells": planned_cells,
        "resume": resume,
        "notes": "Real LLM responses only. No mock/fabricated research data.",
    }
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    _write_summary(run_dir, meta, existing_rows)
    return {
        "rid": rid, "run_dir": run_dir, "results_path": results_path, "meta_path": meta_path,
        "manifest": manifest, "items": items, "available": available, "model_ids": model_ids,
        "prompt_ids": prompt_ids, "gen_params": gen_params, "existing_rows": existing_rows, "done": done, "meta": meta,
    }


def _execute_prepared(ctx: dict[str, Any], max_retries: int = 1) -> dict[str, Any]:
    rid = ctx["rid"]
    run_dir = ctx["run_dir"]
    results_path = ctx["results_path"]
    meta_path = ctx["meta_path"]
    manifest = ctx["manifest"]
    items = ctx["items"]
    available = ctx["available"]
    model_ids = ctx["model_ids"]
    prompt_ids = ctx["prompt_ids"]
    gen_params = ctx["gen_params"]
    meta = ctx["meta"]

    adapters = {mid: model_registry.get_adapter(mid) for mid in model_ids}
    rows = list(ctx["existing_rows"])
    done = set(ctx["done"])
    aborted_reason = None

    try:
        for item in items:
            qid = str(item.get("question_id"))
            question = str(item.get("question") or "")
            reference = item.get("reference_answer")
            for mid in model_ids:
                mcfg = available[mid]
                for pid in prompt_ids:
                    key = (mid, pid, qid)
                    if key in done:
                        continue
                    pv = get_prompt(pid)
                    rendered = pv.render(question)
                    attempt = 0
                    record: dict[str, Any] | None = None
                    while attempt <= max(0, int(max_retries)):
                        attempt += 1
                        t0 = time.perf_counter()
                        try:
                            resp = adapters[mid].generate(rendered, params=gen_params)
                            wall_ms = round((time.perf_counter() - t0) * 1000, 3)
                            ok = bool(getattr(resp, "ok", False))
                            rec = resp.to_dict() if hasattr(resp, "to_dict") else dict(resp)
                            record = {
                                "timestamp": _utc_now(), "run_id": rid, "manifest_id": manifest.get("manifest_id"),
                                "dataset_key": manifest.get("dataset_key"), "task_type": manifest.get("task_type"),
                                "model_id": mid, "provider": mcfg.get("provider"), "model_name": mcfg.get("model"),
                                "hosting": mcfg.get("hosting"), "prompt_id": pid, "prompt_version": pv.version,
                                "question_id": qid, "subset_index": item.get("subset_index"), "source_index": item.get("source_index"),
                                "question": question, "reference_answer": reference, "rendered_prompt": rendered,
                                "generation_params": gen_params, "ok": ok, "status": "ok" if ok else "error",
                                "text": rec.get("text", ""), "error": rec.get("error"), "status_code": rec.get("status_code"),
                                "finish_reason": rec.get("finish_reason"), "latency_ms": rec.get("latency_ms", wall_ms),
                                "usage": rec.get("usage"), "raw_meta": rec.get("raw"), "attempt": attempt,
                            }
                            if ok:
                                break
                            errtxt = str(rec.get("error") or "").lower()
                            sc = rec.get("status_code")
                            if sc == 429 or "quota" in errtxt or "rate limit" in errtxt:
                                aborted_reason = f"Aborted: quota/rate limit for {mid} ({rec.get('error')})"
                                break
                            if attempt <= max_retries:
                                time.sleep(1.5 * attempt)
                                continue
                        except Exception as e:
                            wall_ms = round((time.perf_counter() - t0) * 1000, 3)
                            record = {
                                "timestamp": _utc_now(), "run_id": rid, "manifest_id": manifest.get("manifest_id"),
                                "dataset_key": manifest.get("dataset_key"), "task_type": manifest.get("task_type"),
                                "model_id": mid, "provider": mcfg.get("provider"), "model_name": mcfg.get("model"),
                                "hosting": mcfg.get("hosting"), "prompt_id": pid, "prompt_version": pv.version,
                                "question_id": qid, "subset_index": item.get("subset_index"), "source_index": item.get("source_index"),
                                "question": question, "reference_answer": reference, "rendered_prompt": rendered,
                                "generation_params": gen_params, "ok": False, "status": "error", "text": "",
                                "error": f"{type(e).__name__}: {e}", "status_code": None, "finish_reason": None,
                                "latency_ms": wall_ms, "usage": None, "raw_meta": None, "attempt": attempt,
                            }
                            if attempt <= max_retries:
                                time.sleep(1.5 * attempt)
                                continue
                    if record is None:
                        continue
                    with _LOCK:
                        with results_path.open("a", encoding="utf-8") as f:
                            f.write(json.dumps(record, ensure_ascii=False) + "\n")
                    rows.append(record)
                    done.add(key)
                    _write_summary(run_dir, meta, rows)
                    if aborted_reason:
                        meta["status"] = "aborted"
                        meta["aborted_reason"] = aborted_reason
                        meta["updated_at"] = _utc_now()
                        meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
                        return {"run_id": rid, "path": str(run_dir), "meta": meta, "summary": _write_summary(run_dir, meta, rows)}
            meta["updated_at"] = _utc_now()
            meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")

        summary = _write_summary(run_dir, meta, rows)
        meta["status"] = "completed" if summary.get("pending", 0) == 0 else "partial"
        meta["updated_at"] = _utc_now()
        meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        summary = _write_summary(run_dir, meta, rows)
        return {"run_id": rid, "path": str(run_dir), "meta": meta, "summary": summary}
    except Exception as e:
        meta["status"] = "failed"
        meta["error"] = f"{type(e).__name__}: {e}"
        meta["updated_at"] = _utc_now()
        try:
            meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
            summary = _write_summary(run_dir, meta, rows)
        except Exception:
            summary = {}
        return {"run_id": rid, "path": str(run_dir), "meta": meta, "summary": summary, "error": meta["error"]}


def run_experiment(
    manifest_id: str,
    model_ids: list[str],
    prompt_ids: list[str] | None = None,
    params: dict[str, Any] | None = None,
    run_id: str | None = None,
    resume: bool = True,
    max_retries: int = 1,
) -> dict[str, Any]:
    """Run a real prompt-sensitivity experiment synchronously (persisted incrementally)."""
    ctx = _prepare_experiment(
        manifest_id=manifest_id, model_ids=model_ids, prompt_ids=prompt_ids,
        params=params, run_id=run_id, resume=resume,
    )
    return _execute_prepared(ctx, max_retries=max_retries)


def start_experiment_background(
    manifest_id: str,
    model_ids: list[str],
    prompt_ids: list[str] | None = None,
    params: dict[str, Any] | None = None,
    run_id: str | None = None,
    resume: bool = True,
    max_retries: int = 1,
) -> dict[str, Any]:
    """Validate/prepare and execute in background thread; returns immediately with run info."""
    ctx = _prepare_experiment(
        manifest_id=manifest_id, model_ids=model_ids, prompt_ids=prompt_ids,
        params=params, run_id=run_id, resume=resume,
    )
    rid = ctx["rid"]
    run_dir = ctx["run_dir"]
    meta = ctx["meta"]

    def _target():
        try:
            _execute_prepared(ctx, max_retries=max_retries)
        finally:
            _BG_THREADS.pop(rid, None)

    th = threading.Thread(target=_target, name=f"exp-{rid}", daemon=True)
    _BG_THREADS[rid] = th
    th.start()
    return {
        "run_id": rid, "path": str(run_dir),
        "meta": {**meta, "background": True},
        "summary": _write_summary(run_dir, meta, ctx["existing_rows"]),
        "background": True,
    }
