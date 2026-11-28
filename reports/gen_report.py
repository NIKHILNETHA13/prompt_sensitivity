#!/usr/bin/env python3
"""Generate a research-paper-style PDF report from real AIML-141 artifacts."""
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_LEFT
from reportlab.platypus import (
    BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table, TableStyle,
    KeepTogether, HRFlowable
)
import json, os

ROOT = r"D:\CAPSTONE\prompt_sensitivity"
RUN_ID = "run_2026-11-27T11-51-04Z_44e3e4ed793e"
OUT = os.path.join(ROOT, "reports", "AIML141_Prompt_Sensitivity_Report.pdf")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)

eval_sum = load(os.path.join(ROOT, "data", "evaluations", RUN_ID, "evaluation_summary.json"))
eval_meta = load(os.path.join(ROOT, "data", "evaluations", RUN_ID, "evaluation_meta.json"))
analysis = load(os.path.join(ROOT, "data", "analysis", RUN_ID, "analysis_summary.json"))
analysis_meta = load(os.path.join(ROOT, "data", "analysis", RUN_ID, "analysis_meta.json"))
exp_meta = load(os.path.join(ROOT, "data", "experiments", RUN_ID, "meta.json"))
exp_sum = load(os.path.join(ROOT, "data", "experiments", RUN_ID, "summary.json"))

# ---------- styles ----------
styles = getSampleStyleSheet()
title_s = ParagraphStyle("title", parent=styles["Title"], fontSize=17, leading=21, alignment=TA_CENTER, textColor=colors.HexColor("#1a3a5c"), spaceAfter=2)
subtitle_s = ParagraphStyle("subtitle", parent=styles["Normal"], fontSize=11, leading=14, alignment=TA_CENTER, textColor=colors.HexColor("#555555"), spaceAfter=10)
h1 = ParagraphStyle("h1", parent=styles["Heading1"], fontSize=13, leading=16, textColor=colors.HexColor("#1a3a5c"), spaceBefore=14, spaceAfter=6)
h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=11, leading=14, textColor=colors.HexColor("#2e5a88"), spaceBefore=10, spaceAfter=4)
body = ParagraphStyle("body", parent=styles["Normal"], fontSize=9.5, leading=13, alignment=TA_JUSTIFY, spaceAfter=6)
bullet = ParagraphStyle("bullet", parent=body, leftIndent=14, bulletIndent=4, spaceAfter=3)
caption = ParagraphStyle("caption", parent=styles["Normal"], fontSize=8.5, leading=11, alignment=TA_CENTER, textColor=colors.HexColor("#666666"), spaceBefore=2, spaceAfter=8)
small = ParagraphStyle("small", parent=body, fontSize=8.5, leading=11, alignment=TA_JUSTIFY)

def P(text, style=body):
    return Paragraph(text, style)

def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#888888"))
    canvas.drawString(0.75*inch, 0.5*inch, "AIML-141  Prompt Sensitivity  Research Report")
    canvas.drawRightString(letter[0]-0.75*inch, 0.5*inch, f"Page {doc.page}")
    canvas.setStrokeColor(colors.HexColor("#cccccc"))
    canvas.setLineWidth(0.5)
    canvas.line(0.75*inch, 0.65*inch, letter[0]-0.75*inch, 0.65*inch)
    canvas.restoreState()

doc = BaseDocTemplate(OUT, pagesize=letter, leftMargin=0.75*inch, rightMargin=0.75*inch,
                      topMargin=0.7*inch, bottomMargin=0.85*inch,
                      title="AIML-141 Prompt Sensitivity Report",
                      author="Kilo / AIML-141 Capstone")
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
doc.addPageTemplates([PageTemplate(id="pt", frames=[frame], onPage=header_footer)])

story = []

# ---------- title ----------
story.append(P("Quantifying Prompt Sensitivity in Language Model Evaluation", title_s))
story.append(P("AIML-141  &mdash;  Language Model Evaluation With Prompt Sensitivity Quantified", subtitle_s))
story.append(P("A custom harness-informed evaluation pipeline &mdash; pilot results on GSM8K", subtitle_s))
story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#1a3a5c"), spaceBefore=6, spaceAfter=8))

# ---------- abstract ----------
story.append(P("Abstract", h1))
story.append(P(
    "This report documents AIML-141, a custom pipeline for quantifying how much a large language model's "
    "(LLM) measured accuracy changes across different prompt formulations &mdash; i.e. <b>prompt sensitivity</b>. "
    "Unlike fixed-harness approaches, the pipeline records full generation provenance, scores responses separately "
    "from raw data, and computes per-model&times;per-prompt accuracy with Wilson 95% confidence intervals, "
    "prompt-sensitivity dispersion, model rankings, pairwise ranking reversals versus a baseline prompt, and "
    "Spearman/Kendall rank correlations. "
    "A pilot experiment was run on the GSM8K math-reasoning benchmark (20 questions, fixed seed 42, two models, "
    "five versioned prompts, 200 generation cells). Results show that prompt choice materially affects measured "
    "accuracy: groq_gpt_oss_20b varied from 0.833 to 1.000 across scored prompts (range 0.167, std 0.065), while "
    "ollama_gemma3_4b varied from 0.765 to 0.941 (range 0.176, std 0.071). A substantial share of responses "
    "(34%) were <b>UNSCORABLE</b> because generation hit the max_tokens=256 limit and was truncated, so these "
    "figures should be interpreted as a small-sample pilot with wide confidence intervals rather than definitive "
    "model rankings.", body))
story.append(P(
    "<b>Key finding:</b> measured accuracy is prompt-dependent and model-dependent, and a sizeable fraction of "
    "cells become unscorable under tight token budgets &mdash; both effects must be reported alongside raw accuracy "
    "for any sensitive LLM evaluation claim.", body))

# ---------- introduction ----------
story.append(P("1. Introduction", h1))
story.append(P(
    "LLM evaluation benchmarks report a single accuracy number per model, but that number can shift with the "
    "wording of the prompt given to the model. AIML-141 (\"Language Model Evaluation With Prompt Sensitivity "
    "Quantified\") addresses this by treating the prompt as an experimental factor: the same questions are posed "
    "under multiple prompt variants, and the sensitivity of measured accuracy to prompt choice is quantified. "
    "The design is informed by the EleutherAI lm-evaluation-harness philosophy but implemented as a custom "
    "pipeline so that prompt provenance, generation settings, scoring outcomes, and sensitivity statistics are "
    "all recorded and reproducible.", body))
story.append(P(
    "Objectives: (O1) dataset loading and deterministic sampling; (O2) multi-provider LLM invocation with "
    "full provenance; (O3) versioned prompt templates; (O4) answer evaluation separate from raw responses; "
    "(O5) prompt-sensitivity analysis with uncertainty intervals. Acceptance criteria require stored manifests, "
    "no mocked research data, and saved evaluation/analysis artifacts.", body))

# ---------- methods ----------
story.append(P("2. Methods", h1))

story.append(P("2.1 Dataset", h2))
story.append(P(
    "Benchmark: <b>GSM8K</b> (grade-school math word problems), split <b>test</b>. "
    "Deterministic sampling: <b>n = 20</b> questions, <b>seed = 42</b>, manifest "
    "<code>gsm8k_test_n20_seed42_625ffce2ac9562b8.json</code>. Schema validation passed "
    "(<code>schema_valid: true</code>). Task type: math_reasoning. Reference answers are the gold numeric value "
    "extracted from the GSM8K solution (the value after <code>####</code>).", body))

story.append(P("2.2 Models", h2))
story.append(P(
    "Two models were evaluated in the analyzed run, invoked through a unified adapter layer with real responses "
    "only (no mock/fabricated data):", body))
for m in [
    "<b>groq_gpt_oss_20b</b> &mdash; openai/gpt-oss-20b via Groq (OpenAI-compatible API), temperature 0, top_p 1.",
    "<b>ollama_gemma3_4b</b> &mdash; gemma3:4b via local Ollama at http://127.0.0.1:11434/v1, temperature 0, top_p 1.",
    "<i>Companion run (not yet evaluated):</i> ollama_qwen3_4b (qwen3:4b, local Ollama) added as a third model; "
    "300 cells completed but evaluation/analysis pending at report time.",
]:
    story.append(P(m, bullet))

story.append(P("Generation settings (frozen, task-constant): <code>temperature=0, top_p=1, max_tokens=256</code>. "
               "No per-cell sampling variation; seed fixed at 42 for dataset sampling.", body))

story.append(P("2.3 Prompts", h2))
story.append(P(
    "Five versioned prompt templates (v1), applied identically across models and questions:", body))
prompt_rows = [
    ["Prompt ID", "Name", "Intent"],
    ["P0_BASE", "Baseline", "Plain question, no formatting cue (control)"],
    ["P1_REPHRASE", "Rephrase", "Question reworded, no structural scaffolding"],
    ["P2_STRUCTURED", "Structured", "Explicit Given / Steps / Final answer layout"],
    ["P3_COT_CUE", "Chain-of-thought cue", "Explicit step-by-step reasoning cue"],
    ["P4_OUTPUT_FORMAT", "Output format", "Constrains final-answer presentation"],
]
t = Table(prompt_rows, colWidths=[1.0*inch, 1.6*inch, 3.9*inch])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a3a5c")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE", (0,0), (-1,-1), 8.5),
    ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#bbbbbb")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#eef3f8")]),
    ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("TOPPADDING", (0,0), (-1,-1), 3), ("BOTTOMPADDING", (0,0), (-1,-1), 3),
]))
story.append(t)
story.append(P("Table 1. Versioned prompt templates used in the pilot.", caption))

story.append(P("2.4 Evaluation methodology", h2))
story.append(P(
    "Each generated answer is scored against the GSM8K gold answer. Outcomes:", body))
for m in [
    "<b>CORRECT</b> &mdash; extracted numeric answer equals the gold answer (numeric_match); score 1.0.",
    "<b>INCORRECT</b> &mdash; a numeric answer was extracted but differs from gold (numeric_mismatch); score 0.0.",
    "<b>UNSCORABLE</b> &mdash; no usable answer could be extracted, or generation was invalid/truncated; score null (excluded from accuracy denominator).",
]:
    story.append(P(m, bullet))
story.append(P(
    "Raw experiment results (<code>results.jsonl</code>) are never modified; evaluations are written separately to "
    "<code>data/evaluations/&lt;run_id&gt;/</code>. Extraction prefers explicit markers "
    "(<code>Final answer:</code>, <code>Answer:</code>, <code>####</code>), then falls back to the last numeric "
    "token in the response. Critically, responses cut off by <code>max_tokens</code> (finish_reason "
    "<code>length</code>) are scored <b>UNSCORABLE (truncated_response)</b> rather than having a partial-step "
    "number mistaken for the final answer.", body))

story.append(P("2.5 Sensitivity analysis", h2))
story.append(P(
    "For each model&times;prompt cell with at least one scored response, accuracy = CORRECT / (CORRECT + INCORRECT), "
    "with a <b>Wilson score 95% confidence interval</b> (appropriate for small n). Prompt sensitivity per model is "
    "summarized by mean, variance, std, min, max, and range across the five scored prompt accuracies. Model "
    "rankings per prompt are compared against the baseline prompt (P0_BASE) to detect pairwise ranking reversals; "
    "Spearman and Kendall rank correlations quantify ranking stability. With only two models these correlations "
    "are unstable (|rho|/|tau| near 1.0) and are reported descriptively.", body))

# ---------- results ----------
story.append(P("3. Results", h1))

story.append(P("3.1 Experiment execution", h2))
rows_exec = [
    ["Run ID", "Dataset", "Questions", "Models", "Prompts", "Planned cells", "Completed", "Errors"],
    [RUN_ID, "GSM8K test", "20", "2", "5", "200", "200", "0"],
]
t = Table(rows_exec, colWidths=[2.15*inch, 0.85*inch, 0.62*inch, 0.45*inch, 0.55*inch, 0.72*inch, 0.62*inch, 0.42*inch])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a3a5c")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE", (0,0), (-1,-1), 8),
    ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#bbbbbb")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#eef3f8")]),
    ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("TOPPADDING", (0,0), (-1,-1), 2.5), ("BOTTOMPADDING", (0,0), (-1,-1), 2.5),
]))
story.append(t)
story.append(P("Table 2. Pilot experiment execution (all generations completed, zero errors). "
               "groq latency avg ~767 ms/cell; ollama_gemma3_4b avg ~14,647 ms/cell (local CPU inference).", caption))

story.append(P("3.2 Evaluation outcomes", h2))
c = eval_sum["counts"]
total = eval_sum["rows"]
scored = c["CORRECT"] + c["INCORRECT"]
overall_acc = c["CORRECT"] / scored if scored else 0
rows_out = [
    ["Outcome", "Count", "Share of 200 cells", "Notes"],
    ["CORRECT", str(c["CORRECT"]), f"{c['CORRECT']/total:.1%}", "Extracted answer == gold"],
    ["INCORRECT", str(c["INCORRECT"]), f"{c['INCORRECT']/total:.1%}", "Extracted answer != gold"],
    ["UNSCORABLE", str(c["UNSCORABLE"]), f"{c['UNSCORABLE']/total:.1%}", "Mostly truncated (max_tokens=256) or empty"],
    ["Scored (denominator)", str(scored), f"{scored/total:.1%}", "CORRECT + INCORRECT only"],
    ["Accuracy (scored)", f"{overall_acc:.3f}", f"{overall_acc:.1%} of scored", "Wilson CI not meaningful pooled across models"],
]
t = Table(rows_out, colWidths=[1.7*inch, 0.7*inch, 1.25*inch, 2.85*inch])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a3a5c")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE", (0,0), (-1,-1), 8.5),
    ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#bbbbbb")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#eef3f8")]),
    ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("TOPPADDING", (0,0), (-1,-1), 2.5), ("BOTTOMPADDING", (0,0), (-1,-1), 2.5),
]))
story.append(t)
story.append(P("Table 3. Evaluation outcome counts for run "
               "<code>run_2026-11-15T17-49-17Z_44e3e4ed793e</code> (200 cells). "
               "UNSCORABLE dominance is driven by truncation, not wrong reasoning.", caption))

story.append(P("3.3 Accuracy by model &times; prompt (scored cells only)", h2))
bmp = eval_sum["by_model_prompt"]
acc_rows = [["Model", "Prompt", "Total", "Correct", "Incorrect", "Unscorable", "Scored", "Accuracy", "Wilson 95% CI"]]
for model in ["groq_gpt_oss_20b", "ollama_gemma3_4b"]:
    for pid in ["P0_BASE","P1_REPHRASE","P2_STRUCTURED","P3_COT_CUE","P4_OUTPUT_FORMAT"]:
        cell = bmp[model][pid]
        ci = analysis["per_model_prompt_metrics"][model][pid]["accuracy_ci95"]
        ci_txt = f"[{ci['low']:.3f}, {ci['high']:.3f}]" if ci else "n/a"
        acc_rows.append([
            model.replace("_"," "), pid,
            str(cell["total"]), str(cell["CORRECT"]), str(cell["INCORRECT"]),
            str(cell["UNSCORABLE"]), str(cell["scored"]),
            f"{cell['accuracy']:.3f}", ci_txt,
        ])
t = Table(acc_rows, colWidths=[1.15*inch, 0.85*inch, 0.42*inch, 0.5*inch, 0.55*inch, 0.62*inch, 0.45*inch, 0.62*inch, 1.34*inch])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a3a5c")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE", (0,0), (-1,-1), 7.6),
    ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#bbbbbb")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#eef3f8")]),
    ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("TOPPADDING", (0,0), (-1,-1), 2), ("BOTTOMPADDING", (0,0), (-1,-1), 2),
    ("FONTNAME", (0,1), (0,-1), "Helvetica-Bold"),
    ("ALIGN", (2,1), (-1,-1), "CENTER"),
]))
story.append(t)
story.append(P("Table 4. Per-cell accuracy with Wilson 95% CI. Denominator = scored cells only; "
               "UNSCORABLE cells are reported but excluded from accuracy.", caption))

story.append(P("3.4 Prompt sensitivity per model", h2))
sens_rows = [["Model", "Mean acc.", "Variance", "Std", "Min", "Max", "Range", "Baseline (P0_BASE)"]]
for model in ["groq_gpt_oss_20b", "ollama_gemma3_4b"]:
    s = analysis["per_model_sensitivity"][model]
    sm = s["summary_across_prompts"]
    sens_rows.append([
        model.replace("_"," "),
        f"{sm['mean']:.3f}", f"{sm['variance']:.5f}", f"{sm['std']:.3f}",
        f"{sm['min']:.3f}", f"{sm['max']:.3f}", f"{sm['range']:.3f}",
        f"{s['baseline_accuracy']:.3f}",
    ])
t = Table(sens_rows, colWidths=[1.35*inch, 0.72*inch, 0.7*inch, 0.55*inch, 0.5*inch, 0.5*inch, 0.6*inch, 1.08*inch])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a3a5c")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE", (0,0), (-1,-1), 8.2),
    ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#bbbbbb")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#eef3f8")]),
    ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("TOPPADDING", (0,0), (-1,-1), 2), ("BOTTOMPADDING", (0,0), (-1,-1), 2),
    ("FONTNAME", (0,1), (0,-1), "Helvetica-Bold"),
    ("ALIGN", (1,1), (-1,-1), "CENTER"),
]))
story.append(t)
story.append(P("Table 5. Prompt-sensitivity dispersion across the five prompts (scored cells only). "
               "groq_gpt_oss_20b range 0.167; ollama_gemma3_4b range 0.176.", caption))

story.append(P("3.5 Model rankings and reversals vs. baseline (P0_BASE)", h2))
rev_rows = [["Prompt vs baseline", "Ranking (best&rarr;worst)", "Pairwise reversals", "Kendall tau", "Spearman rho"]]
for r in analysis["ranking_reversals_vs_baseline"]:
    order = " &gt; ".join(m.replace("_"," ") for m in r["order"])
    kt = r["kendall_tau_vs_baseline"]["tau"]
    sp = r["spearman_rho_vs_baseline"]["rho"]
    kt_txt = f"{kt:.2f}" if kt is not None else "n/a"
    sp_txt = f"{sp:.2f}" if sp is not None else "n/a"
    rev_rows.append([
        r["prompt"], order,
        str(r["pairwise_reversals_count"]),
        kt_txt, sp_txt,
    ])
t = Table(rev_rows, colWidths=[1.35*inch, 2.2*inch, 0.95*inch, 0.75*inch, 0.75*inch])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a3a5c")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE", (0,0), (-1,-1), 8.2),
    ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#bbbbbb")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#eef3f8")]),
    ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("TOPPADDING", (0,0), (-1,-1), 2), ("BOTTOMPADDING", (0,0), (-1,-1), 2),
    ("FONTNAME", (0,1), (0,-1), "Helvetica-Bold"),
    ("ALIGN", (2,1), (-1,-1), "CENTER"),
]))
story.append(t)
story.append(P("Table 6. Ranking reversals versus baseline P0_BASE. "
               "Three prompts flip the groq/gemma3 ordering versus baseline; with two models the correlation "
               "statistics are unstable (|tau| = 1.0, p = 1.0) and should be read descriptively.", caption))

# ---------- discussion ----------
story.append(P("4. Discussion and limitations", h1))
story.append(P(
    "<b>Prompt sensitivity is real but small-sample.</b> Both models changed measured accuracy across prompts "
    "(groq: 0.833&rarr;1.000; gemma3: 0.765&rarr;0.941). The direction even reversed between models for some prompts, "
    "so a single prompt can change which model &ldquo;wins&rdquo;.", body))
story.append(P(
    "<b>Truncation dominates unscorability.</b> 68 of 200 cells (34%) were UNSCORABLE, overwhelmingly because "
    "generation hit max_tokens=256 (finish_reason: length) and was cut mid-reasoning. Under the previous scoring "
    "rule these were mis-scored as INCORRECT from partial-step numbers; they are now correctly UNSCORABLE. "
    "Rerunning truncated cells with max_tokens 512&ndash;1024 would convert many UNSCORABLE cells to scored ones "
    "and tighten the confidence intervals.", body))
story.append(P(
    "<b>Wide confidence intervals.</b> With as few as 6&ndash;19 scored cells per cell, Wilson intervals are very "
    "wide (e.g. groq P4: [0.757, 1.000]). Point estimates should not be over-interpreted.", body))
story.append(P(
    "<b>Unstable rankings.</b> With only two models, Spearman/Kendall are &plusmn;1.0 by construction for any "
    "swap, and p-values are 1.0. At least three&ndash;five models are needed for stable ranking statistics.", body))
story.append(P(
    "<b>Pilot scope.</b> n=20 GSM8K questions, seed 42, math_reasoning only, one dataset. Results generalize to "
    "this pilot cell, not to GSM8K overall or to other tasks. A companion run (run_2026-11-16T07-15-42Z) added "
    "ollama_qwen3_4b (300 cells) but remains unevaluated at report time.", body))

# ---------- conclusion ----------
story.append(P("5. Conclusion", h1))
story.append(P(
    "The AIML-141 pipeline successfully records provenance, scores responses separately from raw data, and "
    "quantifies prompt sensitivity with uncertainty. The pilot demonstrates that prompt formulation changes "
    "measured LLM accuracy and that tight token budgets produce many unscorable cells &mdash; both are "
    "reportable, sensitivity-aware findings. Recommended next steps: evaluate/analyze the qwen3 companion run, "
    "rerun truncated cells at higher max_tokens, add more models for stable ranking statistics, and proceed to "
    "Stage 9 (persistence/reproducibility hardening) and Stage 10 (exportable report artifacts).", body))

# ---------- appendix ----------
story.append(P("Appendix. Run metadata", h1))
app_rows = [
    ["Field", "Value"],
    ["Analyzed run", RUN_ID],
    ["Dataset / manifest", "GSM8K test / gsm8k_test_n20_seed42_625ffce2ac9562b8"],
    ["Questions", "20 (seed 42)"],
    ["Models", "groq_gpt_oss_20b (openai/gpt-oss-20b via Groq); ollama_gemma3_4b (gemma3:4b via local Ollama)"],
    ["Prompts", "P0_BASE, P1_REPHRASE, P2_STRUCTURED, P3_COT_CUE, P4_OUTPUT_FORMAT (all v1)"],
    ["Generation params", "temperature=0, top_p=1, max_tokens=256"],
    ["Planned / completed cells", "200 / 200 (0 errors)"],
    ["Evaluated at", eval_meta["created_at"]],
    ["Analyzed at", analysis_meta["created_at"]],
    ["Evaluation rows", "200"],
    ["Companion run (unevaluated)", "run_2026-11-16T07-15-42Z_a09c48fa7652: 300 cells, 3 models (adds ollama_qwen3_4b), completed"],
    ["Artifacts", "data/experiments/, data/evaluations/, data/analysis/ under D:\\CAPSTONE\\prompt_sensitivity"],
]
t = Table(app_rows, colWidths=[1.9*inch, 4.6*inch])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a3a5c")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE", (0,0), (-1,-1), 8.2),
    ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#bbbbbb")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#eef3f8")]),
    ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("FONTNAME", (0,1), (0,-1), "Helvetica-Bold"),
    ("TOPPADDING", (0,0), (-1,-1), 2), ("BOTTOMPADDING", (0,0), (-1,-1), 2),
]))
story.append(t)
story.append(P("Table A1. Run metadata. All responses are real LLM outputs; no mocked research data is used.", caption))

story.append(Spacer(1, 10))
story.append(HRFlowable(width="100%", thickness=0.7, color=colors.HexColor("#cccccc"), spaceBefore=4, spaceAfter=6))
story.append(P("Generated from the AIML-141 pipeline artifacts. "
               "This is a pilot research report; figures are point estimates from n=20 with wide confidence intervals "
               "and should not be cited as definitive model rankings.", small))

doc.build(story)
print("PDF written to", OUT)
