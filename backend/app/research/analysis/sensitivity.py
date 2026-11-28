from __future__ import annotations

import json
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats

from backend.app.core.config import get_settings
from backend.app.research.evaluation.evaluator import evaluations_dir, read_jsonl


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def analysis_dir() -> Path:
    d = get_settings().data_dir / "analysis"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _safe_float(x):
    try:
        if x is None:
            return None
        v = float(x)
        if math.isnan(v) or math.isinf(v):
            return None
        return v
    except Exception:
        return None


def wilson_ci(successes: int, n: int, z: float = 1.96) -> dict[str, Any] | None:
    """Wilson score interval for binomial proportion. Appropriate for small n vs Wald."""
    if n <= 0:
        return None
    phat = successes / n
    denom = 1 + (z * z) / n
    center = (phat + (z * z) / (2 * n)) / denom
    margin = (z / denom) * math.sqrt((phat * (1 - phat) / n) + (z * z) / (4 * n * n))
    lo = max(0.0, center - margin)
    hi = min(1.0, center + margin)
    return {"level": 0.95, "method": "wilson", "low": lo, "high": hi, "z": z}


def rankdata_desc(values: list[float]) -> list[float]:
    # higher value => better rank 1
    arr = np.asarray([-v for v in values], dtype=float)
    return stats.rankdata(arr, method="average").tolist()


def summarize(values: list[float]) -> dict[str, Any]:
    if not values:
        return {"count": 0, "mean": None, "variance": None, "std": None, "min": None, "max": None}
    arr = np.asarray(values, dtype=float)
    mean = float(np.mean(arr))
    var = float(np.var(arr, ddof=1)) if len(arr) > 1 else 0.0
    std = float(np.std(arr, ddof=1)) if len(arr) > 1 else 0.0
    return {
        "count": int(len(arr)),
        "mean": mean,
        "variance": var,
        "std": std,
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
        "range": float(np.max(arr) - np.min(arr)),
    }


def analyze_run(run_id: str, baseline_prompt: str = "P0_BASE", force: bool = False,
                eval_version: str = "v2") -> dict[str, Any]:
    eval_dir = evaluations_dir(eval_version) / run_id
    eval_jsonl = eval_dir / "evaluation.jsonl"
    eval_meta_path = eval_dir / "evaluation_meta.json"
    eval_summary_path = eval_dir / "evaluation_summary.json"
    if not eval_jsonl.exists():
        raise FileNotFoundError(f"Evaluation not found for run {run_id}. Run evaluation first.")

    rows = read_jsonl(eval_jsonl)
    eval_meta = json.loads(eval_meta_path.read_text(encoding="utf-8")) if eval_meta_path.exists() else {}
    eval_summary = json.loads(eval_summary_path.read_text(encoding="utf-8")) if eval_summary_path.exists() else {}

    out_dir = analysis_dir() / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    out_summary_path = out_dir / "analysis_summary.json"
    out_meta_path = out_dir / "analysis_meta.json"
    out_detail_path = out_dir / "analysis_details.json"

    if out_summary_path.exists() and not force:
        return {
            "run_id": run_id,
            "status": "exists",
            "path": str(out_dir),
            "analysis_meta": json.loads(out_meta_path.read_text(encoding="utf-8")) if out_meta_path.exists() else {},
            "analysis_summary": json.loads(out_summary_path.read_text(encoding="utf-8")),
        }

    by_mp: dict[tuple[str, str], dict[str, Any]] = defaultdict(lambda: {"correct": 0, "incorrect": 0, "unscorable": 0})
    prompts_set: set[str] = set()
    models_set: set[str] = set()
    for r in rows:
        m = str(r.get("model_id"))
        p = str(r.get("prompt_id"))
        models_set.add(m)
        prompts_set.add(p)
        ev = r.get("evaluation") or {}
        outc = ev.get("outcome")
        b = by_mp[(m, p)]
        if outc == "CORRECT":
            b["correct"] += 1
        elif outc == "INCORRECT":
            b["incorrect"] += 1
        else:
            b["unscorable"] += 1

    prompts = sorted(prompts_set)
    models = sorted(models_set)

    model_prompt_metrics: dict[str, dict[str, Any]] = {}
    for m in models:
        model_prompt_metrics[m] = {}
        for p in prompts:
            b = by_mp.get((m, p), {"correct": 0, "incorrect": 0, "unscorable": 0})
            scored = b["correct"] + b["incorrect"]
            total = scored + b["unscorable"]
            acc = (b["correct"] / scored) if scored > 0 else None
            model_prompt_metrics[m][p] = {
                "correct": b["correct"],
                "incorrect": b["incorrect"],
                "unscorable": b["unscorable"],
                "scored": scored,
                "total": total,
                "accuracy": acc,
                "accuracy_ci95": wilson_ci(b["correct"], scored) if scored > 0 else None,
            }

    per_model: dict[str, Any] = {}
    for m in models:
        accs: list[float] = []
        acc_by_prompt: dict[str, Any] = {}
        for p in prompts:
            a = model_prompt_metrics[m][p]["accuracy"]
            acc_by_prompt[p] = a
            if a is not None:
                accs.append(float(a))
        summ = summarize(accs)
        base_acc = model_prompt_metrics[m].get(baseline_prompt, {}).get("accuracy")
        diffs: dict[str, Any] = {}
        for p in prompts:
            a = model_prompt_metrics[m][p]["accuracy"]
            if a is None or base_acc is None:
                diffs[p] = None
            else:
                diffs[p] = float(a) - float(base_acc)
        per_model[m] = {
            "accuracy_by_prompt": acc_by_prompt,
            "summary_across_prompts": summ,
            "prompt_sensitivity_range": summ.get("range"),
            "prompt_sensitivity_std": summ.get("std"),
            "prompt_sensitivity_variance": summ.get("variance"),
            "baseline_prompt": baseline_prompt,
            "baseline_accuracy": base_acc,
            "difference_vs_baseline": diffs,
            "n_prompts_scored": summ.get("count", 0),
        }

    rankings_by_prompt: dict[str, Any] = {}
    for p in prompts:
        entries = []
        for m in models:
            a = model_prompt_metrics[m][p]["accuracy"]
            entries.append({"model_id": m, "accuracy": a, "scored": model_prompt_metrics[m][p]["scored"]})
        sortable = [(e["accuracy"] if e["accuracy"] is not None else -1.0, e["model_id"]) for e in entries]
        order = sorted(sortable, key=lambda x: (-x[0], x[1]))
        ranks = {mid: i for i, (_, mid) in enumerate(order, start=1)}
        rankings_by_prompt[p] = {"order": [mid for _, mid in order], "ranks": ranks, "entries": entries}

    baseline_ranks = rankings_by_prompt.get(baseline_prompt, {}).get("ranks", {})
    reversals = []
    for p in prompts:
        if p == baseline_prompt:
            continue
        ranks = rankings_by_prompt[p]["ranks"]
        order = rankings_by_prompt[p]["order"]
        pair_reversals = []
        for i in range(len(models)):
            for j in range(i + 1, len(models)):
                a, b = models[i], models[j]
                if a not in baseline_ranks or b not in baseline_ranks or a not in ranks or b not in ranks:
                    continue
                base_cmp = baseline_ranks[a] - baseline_ranks[b]
                cur_cmp = ranks[a] - ranks[b]
                if base_cmp == 0 or cur_cmp == 0:
                    continue
                if (base_cmp < 0 < cur_cmp) or (base_cmp > 0 > cur_cmp):
                    pair_reversals.append({
                        "pair": [a, b],
                        "baseline": [baseline_ranks[a], baseline_ranks[b]],
                        "current": [ranks[a], ranks[b]],
                    })
        kendall = None
        spearman = None
        if len(models) >= 2 and all(m in baseline_ranks and m in ranks for m in models):
            bv = [baseline_ranks[m] for m in models]
            cv = [ranks[m] for m in models]
            try:
                kt = stats.kendalltau(bv, cv)
                st = stats.spearmanr(bv, cv)
                kendall = {"tau": _safe_float(kt.statistic), "pvalue": _safe_float(kt.pvalue)}
                sp_p = getattr(st, "pvalue", None)
                spearman = {"rho": _safe_float(st.statistic), "pvalue": _safe_float(sp_p)}
            except Exception:
                pass
        reversals.append({
            "prompt": p,
            "baseline_prompt": baseline_prompt,
            "order": order,
            "pairwise_reversals_count": len(pair_reversals),
            "pairwise_reversals": pair_reversals,
            "kendall_tau_vs_baseline": kendall,
            "spearman_rho_vs_baseline": spearman,
        })

    total_compared = sum(len(r["pairwise_reversals"]) for r in reversals)
    uncertainty = {
        "note": "Accuracies are proportions over scored items (CORRECT/INCORRECT); UNSCORABLE excluded from denominator and reported separately. Small per-prompt sample sizes yield wide confidence intervals; interpret sensitivity/ranking/reversals cautiously.",
        "ci_method": "Wilson score 95% CI for per-prompt accuracy when scored>0",
        "correlation_note": "Spearman/Kendall computed over model rank vectors per prompt vs baseline; p-values may be unstable with very few models/prompts.",
    }

    summary = {
        "run_id": run_id,
        "analyzed_at": _utc_now(),
        "source_evaluation": str(eval_jsonl),
        "dataset_key": eval_meta.get("dataset_key"),
        "manifest_id": eval_meta.get("manifest_id"),
        "models": models,
        "prompts": prompts,
        "baseline_prompt": baseline_prompt,
        "per_model_prompt_metrics": model_prompt_metrics,
        "per_model_sensitivity": per_model,
        "rankings_by_prompt": rankings_by_prompt,
        "ranking_reversals_vs_baseline": reversals,
        "totals": {
            "evaluation_rows": len(rows),
            "pairwise_ranking_reversals_vs_baseline": total_compared,
            "outcome_counts": eval_summary.get("counts"),
        },
        "uncertainty": uncertainty,
    }
    details = {
        "run_id": run_id,
        "by_model_prompt_counts": {m: model_prompt_metrics[m] for m in models},
        "rank_vectors": {p: rankings_by_prompt[p]["ranks"] for p in prompts},
    }
    meta = {
        "run_id": run_id,
        "created_at": _utc_now(),
        "analysis_version": "v1",
        "baseline_prompt": baseline_prompt,
        "source_evaluation_dir": str(eval_dir),
    }

    out_summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    out_meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    out_detail_path.write_text(json.dumps(details, indent=2), encoding="utf-8")

    return {"run_id": run_id, "status": "created", "path": str(out_dir), "analysis_meta": meta, "analysis_summary": summary}
