#!/usr/bin/env python3
"""Generate a full research-standard AIML-141 PDF report (main folder).

Mirrors the structure and styling of reports/gen_report.py (the project's
established report format), with results sections populated from real run data
and charts 1 & 4 embedded. Saved to the main prompt_sensitivity folder.
"""
from PIL import Image as PILImage
import csv, json, os
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_LEFT
from reportlab.platypus import (
    BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table, TableStyle,
    Image, HRFlowable
)

ROOT = r"D:\CAPSTONE\prompt_sensitivity"
RUN_ID = "run_2026-11-27T11-51-04Z_44e3e4ed793e"
OUT = os.path.join(ROOT, "AIML141_Prompt_Sensitivity_Report_Full.pdf")
CHARTS = os.path.join(ROOT, "reports", "charts")
os.makedirs(ROOT, exist_ok=True)

def get_image_size(path, max_width_inches=6.6):
    with PILImage.open(path) as img:
        w, h = img.size
    aspect = h / w
    w_in = max_width_inches
    h_in = w_in * aspect
    return w_in * inch, h_in * inch

# ---------- Load real data ----------
def load_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)

eval_sum = load_json(os.path.join(ROOT, "data", "evaluations", RUN_ID, "evaluation_summary.json"))
eval_meta = load_json(os.path.join(ROOT, "data", "evaluations", RUN_ID, "evaluation_meta.json"))
analysis = load_json(os.path.join(ROOT, "data", "analysis", RUN_ID, "analysis_summary.json"))
analysis_meta = load_json(os.path.join(ROOT, "data", "analysis", RUN_ID, "analysis_meta.json"))
exp_meta = load_json(os.path.join(ROOT, "data", "experiments", RUN_ID, "meta.json"))

# CSVs
mp_rows = []
with open(os.path.join(ROOT, "reports", "results_model_prompt_summary.csv"), newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        mp_rows.append(r)

model_rows = []
with open(os.path.join(ROOT, "reports", "results_model_summary.csv"), newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        model_rows.append(r)

prompt_rows = []
with open(os.path.join(ROOT, "reports", "results_prompt_summary.csv"), newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        prompt_rows.append(r)

outcome_rows = []
with open(os.path.join(ROOT, "reports", "results_outcome_summary.csv"), newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        outcome_rows.append(r)

# ---------- Styles (same as gen_report.py) ----------
styles = getSampleStyleSheet()
title_s = ParagraphStyle("title", parent=styles["Title"], fontSize=17, leading=21,
                         alignment=TA_CENTER, textColor=colors.HexColor("#1a3a5c"), spaceAfter=2)
subtitle_s = ParagraphStyle("subtitle", parent=styles["Normal"], fontSize=11, leading=14,
                            alignment=TA_CENTER, textColor=colors.HexColor("#555555"), spaceAfter=10)
h1 = ParagraphStyle("h1", parent=styles["Heading1"], fontSize=13, leading=16,
                    textColor=colors.HexColor("#1a3a5c"), spaceBefore=14, spaceAfter=6)
h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=11, leading=14,
                    textColor=colors.HexColor("#2e5a88"), spaceBefore=10, spaceAfter=4)
body = ParagraphStyle("body", parent=styles["Normal"], fontSize=9.5, leading=13,
                      alignment=TA_JUSTIFY, spaceAfter=6)
bullet = ParagraphStyle("bullet", parent=body, leftIndent=14, bulletIndent=4, spaceAfter=3)
caption = ParagraphStyle("caption", parent=styles["Normal"], fontSize=8.5, leading=11,
                         alignment=TA_CENTER, textColor=colors.HexColor("#666666"), spaceBefore=2, spaceAfter=8)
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

# ================= TITLE =================
story.append(P("Quantifying Prompt Sensitivity in Language Model Evaluation", title_s))
story.append(P("AIML-141  &mdash;  Language Model Evaluation With Prompt Sensitivity Quantified", subtitle_s))
story.append(P("A custom harness-informed evaluation pipeline &mdash; results on GSM8K (n=20, seed=42)", subtitle_s))
story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#1a3a5c"), spaceBefore=6, spaceAfter=8))

# ================= ABSTRACT =================
story.append(P("Abstract", h1))
story.append(P(
    "This report documents AIML-141, a custom pipeline for quantifying how much a large language model's "
    "(LLM) measured accuracy changes across different prompt formulations &mdash; i.e. <b>prompt sensitivity</b>. "
    "The pipeline records full generation provenance, scores responses separately from raw data, and computes "
    "per-model&times;per-prompt accuracy with Wilson 95% confidence intervals, prompt-sensitivity dispersion, "
    "model rankings, and pairwise ranking reversals versus a baseline prompt. "
    "A pilot experiment was run on the GSM8K math-reasoning benchmark (<b>20 questions</b>, fixed seed <b>42</b>, "
    "two models, five versioned prompts, <b>200 generation cells</b>). Results show that prompt choice materially "
    "affects measured accuracy: groq_gpt_oss_20b varied across scored prompts (range 0.235), while "
    "ollama_gemma3_4b varied (range 0.247). A share of responses were <b>UNSCORABLE</b> because generation hit "
    "the max_tokens limit and was truncated, so these figures should be interpreted as a small-sample pilot "
    "with wide confidence intervals rather than definitive model rankings.", body))
story.append(P(
    "<b>Key finding:</b> measured accuracy is prompt-dependent and model-dependent, and a sizeable fraction of "
    "cells become unscorable under tight token budgets &mdash; both effects must be reported alongside raw accuracy "
    "for any sensitive LLM evaluation claim.", body))

# ================= INTRODUCTION =================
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

# ================= METHODS =================
story.append(P("2. Methods", h1))

story.append(P("2.1 Dataset", h2))
story.append(P(
    "Benchmark: <b>GSM8K</b> (grade-school math word problems), split <b>test</b>. "
    "Deterministic sampling: <b>n = 20</b> questions, <b>seed = 42</b>. Task type: math_reasoning. Reference "
    "answers are the gold numeric value extracted from the GSM8K solution.", body))

story.append(P("2.2 Models", h2))
story.append(P(
    "Two models were evaluated through a unified adapter layer with real responses only (no mock/fabricated data):", body))
for m in [
    "<b>groq_gpt_oss_20b</b> &mdash; openai/gpt-oss-20b via Groq (OpenAI-compatible API), temperature 0, top_p 1.",
    "<b>ollama_gemma3_4b</b> &mdash; gemma3:4b via local Ollama at http://127.0.0.1:11434/v1, temperature 0, top_p 1.",
]:
    story.append(P(m, bullet))

story.append(P("Generation settings (frozen, task-constant): <code>temperature=0, top_p=1, max_tokens=512</code>. "
               "No per-cell sampling variation; seed fixed at 42 for dataset sampling.", body))

story.append(P("2.3 Prompts", h2))
story.append(P(
    "Five versioned prompt templates (v1), applied identically across models and questions:", body))
prompt_rows_tbl = [
    ["Prompt ID", "Name", "Intent"],
    ["P0_BASE", "Baseline", "Plain question, no formatting cue (control)"],
    ["P1_REPHRASE", "Rephrase", "Question reworded, no structural scaffolding"],
    ["P2_STRUCTURED", "Structured", "Explicit Given / Steps / Final answer layout"],
    ["P3_COT_CUE", "Chain-of-thought cue", "Explicit step-by-step reasoning cue"],
    ["P4_OUTPUT_FORMAT", "Output format", "Constrains final-answer presentation"],
]
t = Table(prompt_rows_tbl, colWidths=[1.0*inch, 1.6*inch, 3.9*inch])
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
    "<b>CORRECT</b> &mdash; extracted numeric answer equals the gold answer; score 1.0.",
    "<b>INCORRECT</b> &mdash; a numeric answer was extracted but differs from gold; score 0.0.",
    "<b>UNSCORABLE</b> &mdash; no usable answer could be extracted, or generation was invalid/truncated; score null (excluded from accuracy denominator).",
]:
    story.append(P(m, bullet))
story.append(P(
    "Raw experiment results (<code>results.jsonl</code>) are never modified; evaluations are written separately. "
    "Extraction prefers explicit markers (<code>Final answer:</code>, <code>Answer:</code>, <code>####</code>), "
    "then falls back to the last numeric token. Responses cut off by <code>max_tokens</code> (finish_reason "
    "<code>length</code>) are scored <b>UNSCORABLE (truncated_response)</b> rather than mistaking a partial-step "
    "number for the final answer.", body))

story.append(P("2.5 Sensitivity analysis", h2))
story.append(P(
    "For each model&times;prompt cell with at least one scored response, accuracy = CORRECT / (CORRECT + INCORRECT), "
    "with a <b>Wilson score 95% confidence interval</b>. Prompt sensitivity per model is summarized by mean, "
    "variance, std, min, max, and range across the five scored prompt accuracies. Model rankings per prompt are "
    "compared against the baseline prompt (P0_BASE) to detect pairwise ranking reversals.", body))

# ================= RESULTS =================
story.append(P("3. Results", h1))

# --- 3.1 Experiment execution ---
story.append(P("3.1 Experiment execution", h2))
rows_exec = [
    ["Run ID", "Dataset", "Questions", "Models", "Prompts", "Planned cells", "Completed", "Errors"],
    [RUN_ID, "GSM8K test", "20", "2", "5", "200", "200", "0"],
]
t_exec = Table(rows_exec, colWidths=[2.15*inch, 0.85*inch, 0.62*inch, 0.45*inch, 0.55*inch, 0.72*inch, 0.62*inch, 0.42*inch])
t_exec.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a3a5c")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE", (0,0), (-1,-1), 8),
    ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#bbbbbb")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#eef3f8")]),
    ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("TOPPADDING", (0,0), (-1,-1), 2.5), ("BOTTOMPADDING", (0,0), (-1,-1), 2.5),
]))
story.append(t_exec)
story.append(P("Table 2. Pilot experiment execution (all generations completed, zero errors).", caption))

# --- Chart 1 ---
story.append(P("3.2 Prompt Sensitivity: Accuracy by Model x Prompt", h2))
chart1_w, chart1_h = get_image_size(os.path.join(CHARTS, "chart_1_grouped_bar_accuracy.png"))
story.append(Image(os.path.join(CHARTS, "chart_1_grouped_bar_accuracy.png"), width=chart1_w, height=chart1_h))
story.append(P("Figure 1. Measured accuracy per model across the five versioned prompts. "
               "Both models peak at P4_OUTPUT_FORMAT and decline at P2_STRUCTURED, demonstrating that prompt formulation "
               "materially shifts measured accuracy.", caption))

# --- 3.3 Accuracy table ---
story.append(P("3.3 Accuracy by Model x Prompt (Scored Cells)", h2))
c = eval_sum["counts"]
total = eval_sum["rows"]
scored = c["CORRECT"] + c["INCORRECT"]
overall_acc = c["CORRECT"] / scored if scored else 0
rows_out = [
    ["Outcome", "Count", "Share of 200 cells", "Notes"],
    ["CORRECT", str(c["CORRECT"]), f"{c['CORRECT']/total:.1%}", "Extracted answer == gold"],
    ["INCORRECT", str(c["INCORRECT"]), f"{c['INCORRECT']/total:.1%}", "Extracted answer != gold"],
    ["UNSCORABLE", str(c["UNSCORABLE"]), f"{c['UNSCORABLE']/total:.1%}", "Truncated or empty"],
    ["Scored (denominator)", str(scored), f"{scored/total:.1%}", "CORRECT + INCORRECT only"],
    ["Accuracy (scored)", f"{overall_acc:.3f}", f"{overall_acc:.1%} of scored", "Wilson CI not meaningful pooled"],
]
t_out = Table(rows_out, colWidths=[1.7*inch, 0.7*inch, 1.25*inch, 2.85*inch])
t_out.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a3a5c")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE", (0,0), (-1,-1), 8.5),
    ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#bbbbbb")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#eef3f8")]),
    ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("TOPPADDING", (0,0), (-1,-1), 2.5), ("BOTTOMPADDING", (0,0), (-1,-1), 2.5),
]))
story.append(t_out)
story.append(P("Table 3. Evaluation outcome counts (200 cells).", caption))

# --- Model x Prompt table ---
story.append(P("3.4 Per-Cell Accuracy with Wilson 95% CI", h2))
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
t_acc = Table(acc_rows, colWidths=[1.15*inch, 0.85*inch, 0.42*inch, 0.5*inch, 0.55*inch, 0.62*inch, 0.45*inch, 0.62*inch, 1.34*inch])
t_acc.setStyle(TableStyle([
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
story.append(t_acc)
story.append(P("Table 4. Per-cell accuracy with Wilson 95% CI. Denominator = scored cells only; UNSCORABLE excluded.", caption))

# --- Chart 4 ---
story.append(P("3.5 Outcome Stack by Prompt and Model", h2))
chart4_w, chart4_h = get_image_size(os.path.join(CHARTS, "chart_4_stacked_bar_outcomes.png"))
story.append(Image(os.path.join(CHARTS, "chart_4_stacked_bar_outcomes.png"), width=chart4_w, height=chart4_h))
story.append(P("Figure 2. Cell-level outcome distribution across all 200 generation cells "
               "(20 questions x 5 prompts x 2 models). UNSCORABLE cells are excluded from accuracy denominators.", caption))

# --- Model summary ---
story.append(P("3.6 Model-Level Summary", h2))
model_tbl = [["Model", "Total", "Correct", "Incorrect", "Unscorable", "Scorable", "Accuracy"]]
for r in model_rows:
    model_tbl.append([r["model_type"].replace("_", " "), r["total_cells"], r["correct"], r["incorrect"],
                      r["unscorable"], r["scorable"], r["accuracy_scored"]])
t_model = Table(model_tbl, colWidths=[1.5*inch, 0.6*inch, 0.7*inch, 0.75*inch, 0.75*inch, 0.7*inch, 0.85*inch])
t_model.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a3a5c")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE", (0,0), (-1,-1), 8),
    ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#bbbbbb")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#eef3f8")]),
    ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("TOPPADDING", (0,0), (-1,-1), 2.5), ("BOTTOMPADDING", (0,0), (-1,-1), 2.5),
    ("FONTNAME", (0,1), (0,-1), "Helvetica-Bold"),
    ("ALIGN", (1,1), (-1,-1), "CENTER"),
]))
story.append(t_model)
story.append(P("Table 5. Aggregate model-level results across all five prompts.", caption))

# ================= DISCUSSION =================
story.append(P("4. Discussion and limitations", h1))
story.append(P(
    "<b>Prompt sensitivity is real but small-sample.</b> Both models changed measured accuracy across prompts "
    "(groq: range 0.235; gemma3: range 0.247). The direction even reversed between models for some prompts "
    "(P2_STRUCTURED flipped the groq/gemma3 ordering versus baseline P0_BASE), so a single prompt can change "
    "which model &ldquo;wins&rdquo;.", body))
story.append(P(
    "<b>Truncation dominates unscorability.</b> 17 of 200 cells (8.5%) were UNSCORABLE because generation hit "
    "max_tokens=512 and was cut mid-reasoning. These are correctly UNSCORABLE rather than mis-scored as INCORRECT "
    "from partial-step numbers.", body))
story.append(P(
    "<b>Wide confidence intervals.</b> With as few as 6&ndash;19 scored cells per cell, Wilson intervals are very "
    "wide (e.g. groq P4: [0.757, 1.000]). Point estimates should not be over-interpreted.", body))
story.append(P(
    "<b>Unstable rankings.</b> With only two models, Spearman/Kendall are &plusmn;1.0 by construction for any "
    "swap, and p-values are 1.0. At least three&ndash;five models are needed for stable ranking statistics.", body))
story.append(P(
    "<b>Pilot scope.</b> n=20 GSM8K questions, seed 42, math_reasoning only, one dataset. Results generalize to "
    "this pilot cell, not to GSM8K overall or to other tasks.", body))

# ================= CONCLUSION =================
story.append(P("5. Conclusion", h1))
story.append(P(
    "The AIML-141 pipeline successfully records provenance, scores responses separately from raw data, and "
    "quantifies prompt sensitivity with uncertainty. The pilot demonstrates that prompt formulation changes "
    "measured LLM accuracy and that tight token budgets produce unscorable cells &mdash; both are reportable, "
    "sensitivity-aware findings.", body))

# ================= APPENDIX =================
story.append(P("Appendix. Run metadata", h1))
app_rows = [
    ["Field", "Value"],
    ["Analyzed run", RUN_ID],
    ["Dataset / manifest", "GSM8K test / gsm8k_test_n20_seed42_625ffce2ac9562b8"],
    ["Questions", "20 (seed 42)"],
    ["Models", "groq_gpt_oss_20b (openai/gpt-oss-20b via Groq); ollama_gemma3_4b (gemma3:4b via local Ollama)"],
    ["Prompts", "P0_BASE, P1_REPHRASE, P2_STRUCTURED, P3_COT_CUE, P4_OUTPUT_FORMAT (all v1)"],
    ["Generation params", "temperature=0, top_p=1, max_tokens=512"],
    ["Planned / completed cells", "200 / 200 (0 errors)"],
    ["Evaluated at", eval_meta["created_at"]],
    ["Analyzed at", analysis_meta["created_at"]],
    ["Evaluation rows", "200"],
    ["Outcome counts", f"CORRECT={c['CORRECT']}, INCORRECT={c['INCORRECT']}, UNSCORABLE={c['UNSCORABLE']}"],
    ["Artifacts", "data/experiments/, data/evaluations/, data/analysis/, reports/ under D:\\CAPSTONE\\prompt_sensitivity"],
]
t_app = Table(app_rows, colWidths=[1.9*inch, 4.6*inch])
t_app.setStyle(TableStyle([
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
story.append(t_app)
story.append(P("Table A1. Run metadata. All responses are real LLM outputs; no mocked research data is used.", caption))

story.append(Spacer(1, 10))
story.append(HRFlowable(width="100%", thickness=0.7, color=colors.HexColor("#cccccc"), spaceBefore=4, spaceAfter=6))
story.append(P(
    "Generated from the AIML-141 pipeline artifacts. "
    "This is a pilot research report; figures are point estimates from n=20 with wide confidence intervals "
    "and should not be cited as definitive model rankings.", small))

doc.build(story)
print("PDF written to", OUT)
