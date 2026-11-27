from __future__ import annotations

import json
import random
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from datasets import load_dataset, get_dataset_split_names, get_dataset_config_names

from backend.app.core.config import get_settings
from backend.app.research.datasets.registry import get_meta

_CACHE: dict[tuple, Any] = {}


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _hash(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _manifests_dir() -> Path:
    d = get_settings().data_dir / "manifests"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _resolve_split(meta: dict, requested: str) -> str:
    avail = meta.get("available_splits", [])
    if requested in avail:
        return requested
    raise ValueError(f"Split '{requested}' not available for {meta['key']}. Available: {avail}")


def _load_hf(meta: dict, split: str):
    key = (meta["hf_path"], meta.get("hf_config"), split)
    if key in _CACHE:
        return _CACHE[key]
    ds = load_dataset(meta["hf_path"], meta.get("hf_config"), split=split)
    _CACHE[key] = ds
    return ds


def _extract_ref_answer(meta: dict, row: dict) -> Any:
    af = meta.get("answer_field")
    if af is None:
        # instruction-following: constraints are the reference
        return {
            "instruction_id_list": row.get("instruction_id_list"),
            "kwargs": row.get("kwargs"),
        }
    val = row.get(af)
    # gsm8k convenience: extract final numeric segment if present
    if meta["key"] == "gsm8k" and isinstance(val, str) and "####" in val:
        return {"raw": val, "gold": val.split("####")[-1].strip()}
    return val


def _question_id(meta: dict, row: dict, split: str, idx: int) -> str:
    idf = meta.get("id_field")
    if idf and row.get(idf) is not None:
        return str(row.get(idf))
    return f"{meta['key']}_{split}_{idx}"


def validate_dataset(meta: dict, split: str) -> dict:
    ds = _load_hf(meta, split)
    required = meta.get("required_fields", [])
    fields = list(ds.column_names) if hasattr(ds, "column_names") else (list(ds[0].keys()) if len(ds) else [])
    missing = [f for f in required if f not in fields]
    # sample checks
    checked = min(len(ds), 50)
    bad = 0
    for i in range(checked):
        r = ds[i]
        for f in required:
            v = r.get(f)
            if v is None or (isinstance(v, str) and not v.strip()):
                bad += 1
                break
    # provenance/version best-effort
    provenance = {
        "provider": "huggingface_datasets",
        "hf_path": meta["hf_path"],
        "hf_config": meta.get("hf_config"),
        "split": split,
        "num_rows": len(ds),
        "fields": fields,
    }
    try:
        info = getattr(ds, "info", None)
        if info:
            provenance["dataset_version"] = getattr(info, "version", None) and str(info.version)
            provenance["description"] = getattr(info, "description", None)
            provenance["homepage"] = getattr(info, "homepage", None)
            provenance["license"] = getattr(info, "license", None)
            provenance["citation"] = getattr(info, "citation", None)
    except Exception:
        pass
    try:
        builder = getattr(ds, "_fingerprint", None) or getattr(ds, "fingerprint", None)
        if builder:
            provenance["fingerprint"] = str(builder)
    except Exception:
        pass
    return {
        "key": meta["key"],
        "name": meta["name"],
        "split": split,
        "num_records": len(ds),
        "fields": fields,
        "required_fields": required,
        "missing_required_fields": missing,
        "schema_valid": len(missing) == 0,
        "sample_checked": checked,
        "sample_bad_rows": bad,
        "provenance": provenance,
        "answer_format": meta.get("answer_format"),
        "task_type": meta.get("task_type"),
        "evaluation": meta.get("evaluation"),
    }


def get_info(key: str, split: str | None = None) -> dict:
    meta = get_meta(key)
    split = _resolve_split(meta, split or meta.get("default_split", meta["available_splits"][0]))
    v = validate_dataset(meta, split)
    v["meta"] = {k: val for k, val in meta.items() if k not in {"required_fields"}}
    v["approx_download"] = meta.get("approx_download")
    v["zero_cost"] = True
    return v


def sample_questions(key: str, split: str, n: int = 10, seed: int = 42, offset: int = 0) -> dict:
    meta = get_meta(key)
    split = _resolve_split(meta, split)
    ds = _load_hf(meta, split)
    total = len(ds)
    n = max(1, min(int(n), total))
    offset = max(0, min(int(offset), max(0, total - 1)))
    # deterministic sample by seed over indices (stable for given seed/n)
    rng = random.Random(int(seed))
    indices = list(range(total))
    rng.shuffle(indices)
    chosen = indices[offset: offset + n]
    rows = []
    for i, idx in enumerate(chosen):
        r = ds[int(idx)]
        qf = meta.get("question_field")
        rows.append({
            "subset_index": offset + i,
            "source_index": int(idx),
            "question_id": _question_id(meta, r, split, int(idx)),
            "question": r.get(qf),
            "reference_answer": _extract_ref_answer(meta, r),
            "raw": r,  # includes full record for inspection (options/choices/constraints)
        })
    return {
        "key": key,
        "split": split,
        "total_in_split": total,
        "count": len(rows),
        "seed": seed,
        "offset": offset,
        "rows": rows,
    }


def create_manifest(key: str, split: str, n_questions: int = 20, seed: int = 42) -> dict:
    meta = get_meta(key)
    split = _resolve_split(meta, split)
    ds = _load_hf(meta, split)
    validation = validate_dataset(meta, split)
    total = len(ds)
    n = max(1, min(int(n_questions), total))
    rng = random.Random(int(seed))
    indices = list(range(total))
    rng.shuffle(indices)
    chosen = indices[:n]
    items = []
    for i, idx in enumerate(chosen):
        r = ds[int(idx)]
        items.append({
            "subset_index": i,
            "source_index": int(idx),
            "question_id": _question_id(meta, r, split, int(idx)),
            "question": r.get(meta.get("question_field")),
            "reference_answer": _extract_ref_answer(meta, r),
            "record": r,
        })
    identity = {"dataset": key, "split": split, "n": n, "seed": seed, "hf_path": meta["hf_path"], "hf_config": meta.get("hf_config")}
    manifest_id = f"{key}_{split}_n{n}_seed{seed}_{_hash(identity)}"
    manifest = {
        "manifest_id": manifest_id,
        "created_at": _now(),
        "dataset_key": key,
        "dataset_name": meta["name"],
        "hf_path": meta["hf_path"],
        "hf_config": meta.get("hf_config"),
        "split": split,
        "task_type": meta.get("task_type"),
        "answer_format": meta.get("answer_format"),
        "selection": {"method": "seeded_shuffle_take_n", "seed": seed, "n_questions": n, "total_in_split": total, "source_indices": chosen},
        "question_ids": [x["question_id"] for x in items],
        "validation": {k: validation[k] for k in ["schema_valid", "missing_required_fields", "sample_checked", "sample_bad_rows", "num_records"]},
        "provenance": validation.get("provenance", {}),
        "items": items,
    }
    mdir = _manifests_dir()
    mpath = mdir / f"{manifest_id}.json"
    mpath.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    # summary without full items for listing
    summary = {k: v for k, v in manifest.items() if k != "items"}
    summary["path"] = str(mpath)
    summary["items_count"] = len(items)
    return {"manifest": summary, "path": str(mpath)}


def list_manifests(dataset_key: str | None = None) -> list[dict]:
    out = []
    for p in sorted(_manifests_dir().glob("*.json"), reverse=True):
        try:
            m = json.loads(p.read_text(encoding="utf-8"))
            if dataset_key and m.get("dataset_key") != dataset_key:
                continue
            s = {k: v for k, v in m.items() if k != "items"}
            s["path"] = str(p)
            s["items_count"] = len(m.get("items", []))
            out.append(s)
        except Exception:
            continue
    return out
