#!/usr/bin/env python3
"""Generate comprehensive results-section CSVs for AIML-141 GSM8K pilot run."""
import json, os, csv

ROOT = r"D:\CAPSTONE\prompt_sensitivity"
RUN_ID = "run_2026-11-27T11-51-04Z_44e3e4ed793e"
OUT_DIR = os.path.join(ROOT, "reports")
os.makedirs(OUT_DIR, exist_ok=True)

eval_rows = [json.loads(l) for l in open(
    os.path.join(ROOT, "data", "evaluations", RUN_ID, "evaluation.jsonl"),
    encoding="utf-8")]

# 1. Cell-level results: every question x prompt x model cell
cell_rows = []
for r in eval_rows:
    ev = r["evaluation"]
    outcome = ev.get("outcome")
    ref = r.get("reference_answer") or {}
    gold = ref.get("gold") if isinstance(ref, dict) else None
    answerable = "Yes" if gold is not None else "No"
    scorable = "Yes" if outcome in ("CORRECT", "INCORRECT") else "No"
    correct = "Yes" if outcome == "CORRECT" else "No"
    wrong = "Yes" if outcome == "INCORRECT" else "No"
    cell_rows.append([
        r["question_id"],
        r["prompt_id"],
        r["model_id"],
        (ref.get("raw") or "") if isinstance(ref, dict) else "",
        gold,
        ev.get("extracted_answer"),
        (r.get("original_text") or ""),
        answerable,
        scorable,
        correct,
        wrong,
        outcome,
        r.get("finish_reason"),
    ])

with open(os.path.join(OUT_DIR, "results_cell_level.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["case_no","question_id","prompt_type","model_type","question_text",
                "ground_truth_answer","model_extracted_answer","model_full_reply",
                "answerable","scorable","correct","wrong","outcome","finish_reason"])
    for i, row in enumerate(cell_rows, 1):
        w.writerow([i] + row)

# 2. Model x Prompt summary
from collections import defaultdict
mp = defaultdict(lambda: {"total":0,"CORRECT":0,"INCORRECT":0,"UNSCORABLE":0,
                          "answerable":0,"scorable":0})
for r in eval_rows:
    ev = r["evaluation"]; outcome = ev.get("outcome")
    key = (r["model_id"], r["prompt_id"])
    mp[key]["total"] += 1
    mp[key][outcome] += 1
    if outcome in ("CORRECT","INCORRECT"):
        mp[key]["scorable"] += 1
    ref = r.get("reference_answer") or {}
    if isinstance(ref, dict) and ref.get("gold") is not None:
        mp[key]["answerable"] += 1

mp_rows = []
for (m, p), v in sorted(mp.items()):
    scored = v["CORRECT"] + v["INCORRECT"]
    acc = v["CORRECT"] / scored if scored else None
    mp_rows.append([m, p, v["total"], v["CORRECT"], v["INCORRECT"], v["UNSCORABLE"],
                    v["scorable"], v["answerable"], f"{acc:.3f}" if acc is not None else "n/a",
                    f"{(v['CORRECT']/v['total']*100):.1f}%"])
mp_rows.sort(key=lambda x: (x[0], x[1]))
with open(os.path.join(OUT_DIR, "results_model_prompt_summary.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["model_type","prompt_type","total_cells","correct","incorrect","unscorable",
                "scorable","answerable","accuracy_scored","accuracy_of_total"])
    w.writerows(mp_rows)

# 3. Model summary
model_summary = defaultdict(lambda: {"total":0,"CORRECT":0,"INCORRECT":0,"UNSCORABLE":0,"scorable":0})
for r in eval_rows:
    ev = r["evaluation"]; outcome = ev.get("outcome")
    m = r["model_id"]
    model_summary[m]["total"] += 1
    model_summary[m][outcome] += 1
    if outcome in ("CORRECT","INCORRECT"):
        model_summary[m]["scorable"] += 1

with open(os.path.join(OUT_DIR, "results_model_summary.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["model_type","total_cells","correct","incorrect","unscorable","scorable","accuracy_scored","accuracy_of_total"])
    for m in sorted(model_summary):
        v = model_summary[m]
        scored = v["CORRECT"] + v["INCORRECT"]
        acc = v["CORRECT"] / scored if scored else None
        w.writerow([m, v["total"], v["CORRECT"], v["INCORRECT"], v["UNSCORABLE"], v["scorable"],
                    f"{acc:.3f}" if acc is not None else "n/a",
                    f"{(v['CORRECT']/v['total']*100):.1f}%"])

# 4. Prompt summary
prompt_summary = defaultdict(lambda: {"total":0,"CORRECT":0,"INCORRECT":0,"UNSCORABLE":0,"scorable":0})
for r in eval_rows:
    ev = r["evaluation"]; outcome = ev.get("outcome")
    p = r["prompt_id"]
    prompt_summary[p]["total"] += 1
    prompt_summary[p][outcome] += 1
    if outcome in ("CORRECT","INCORRECT"):
        prompt_summary[p]["scorable"] += 1

with open(os.path.join(OUT_DIR, "results_prompt_summary.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["prompt_type","total_cells","correct","incorrect","unscorable","scorable","accuracy_scored","accuracy_of_total"])
    for p in sorted(prompt_summary):
        v = prompt_summary[p]
        scored = v["CORRECT"] + v["INCORRECT"]
        acc = v["CORRECT"] / scored if scored else None
        w.writerow([p, v["total"], v["CORRECT"], v["INCORRECT"], v["UNSCORABLE"], v["scorable"],
                    f"{acc:.3f}" if acc is not None else "n/a",
                    f"{(v['CORRECT']/v['total']*100):.1f}%"])

# 5. Overall outcome summary
total = len(eval_rows)
counts = {"CORRECT":0,"INCORRECT":0,"UNSCORABLE":0}
for r in eval_rows:
    counts[r["evaluation"]["outcome"]] += 1
scored = counts["CORRECT"] + counts["INCORRECT"]

with open(os.path.join(OUT_DIR, "results_outcome_summary.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["metric","value","share_of_total"])
    w.writerow(["total_cells", total, "100.0%"])
    w.writerow(["answerable_cells", total, "100.0%"])
    w.writerow(["scorable_cells", scored, f"{scored/total*100:.1f}%"])
    w.writerow(["CORRECT", counts["CORRECT"], f"{counts['CORRECT']/total*100:.1f}%"])
    w.writerow(["INCORRECT", counts["INCORRECT"], f"{counts['INCORRECT']/total*100:.1f}%"])
    w.writerow(["UNSCORABLE", counts["UNSCORABLE"], f"{counts['UNSCORABLE']/total*100:.1f}%"])
    w.writerow(["accuracy_scored", counts["CORRECT"]/scored if scored else 0, f"{(counts['CORRECT']/scored*100):.1f}% of scored"])

print("Generated CSVs in reports/:")
for fn in ["results_cell_level.csv","results_model_prompt_summary.csv","results_model_summary.csv",
           "results_prompt_summary.csv","results_outcome_summary.csv"]:
    print(f"  {fn}")
