#!/usr/bin/env python3
"""Generate IEEE two-column conference paper for AIML-141 - clean version."""
import json, os, csv
from PIL import Image as PILImage
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_LEFT
from reportlab.platypus import (
    BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table, TableStyle,
    Image, HRFlowable, KeepTogether, FrameBreak, NextPageTemplate
)
from reportlab.pdfgen import canvas

ROOT = r"D:\CAPSTONE\prompt_sensitivity"
OUT = os.path.join(ROOT, "AIML141_IEEE_Paper.pdf")
CHARTS = os.path.join(ROOT, "reports", "charts")
os.makedirs(ROOT, exist_ok=True)

# ---------- Data ----------
def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)

eval_sum = load(os.path.join(ROOT, "data", "evaluations", "run_2026-11-27T11-51-04Z_44e3e4ed793e", "evaluation_summary.json"))
analysis = load(os.path.join(ROOT, "data", "analysis", "run_2026-11-27T11-51-04Z_44e3e4ed793e", "analysis_summary.json"))

def get_image_size(path, max_width):
    with PILImage.open(path) as img:
        w, h = img.size
    return max_width, max_width * (h / w)

# ---------- Page geometry ----------
PAGE_W, PAGE_H = letter
LEFT_M = 0.75 * inch
RIGHT_M = 0.75 * inch
TOP_M = 0.75 * inch
BOT_M = 0.75 * inch
GUTTER = 0.25 * inch
COL_W = (PAGE_W - LEFT_M - RIGHT_M - GUTTER) / 2
COL_H = PAGE_H - TOP_M - BOT_M
FULL_W = PAGE_W - LEFT_M - RIGHT_M

# ---------- Styles ----------
TS = "Times-Roman"
TSB = "Times-Bold"
TSI = "Times-Italic"
TSBI = "Times-BoldItalic"

title_s = ParagraphStyle("title", fontName=TSB, fontSize=22, leading=26, alignment=TA_CENTER,
                         textColor=colors.black, spaceAfter=4)
author_s = ParagraphStyle("author", fontName=TSB, fontSize=11, leading=13, alignment=TA_CENTER,
                          textColor=colors.black, spaceAfter=2)
affil_s = ParagraphStyle("affil", fontName=TSI, fontSize=9, leading=11, alignment=TA_CENTER,
                         textColor=colors.HexColor("#222222"), spaceAfter=2)
body_s = ParagraphStyle("body", fontName=TS, fontSize=10, leading=12, alignment=TA_JUSTIFY,
                        firstLineIndent=0.2*inch, spaceAfter=6, spaceBefore=0)
sec_s = ParagraphStyle("sec", fontName=TSB, fontSize=10.5, leading=13, alignment=TA_CENTER,
                       textColor=colors.black, spaceBefore=12, spaceAfter=6)
subsec_s = ParagraphStyle("subsec", fontName=TSBI, fontSize=10, leading=12, alignment=TA_LEFT,
                          leftIndent=0.15*inch, spaceBefore=8, spaceAfter=3)
cap_s = ParagraphStyle("cap", fontName=TS, fontSize=8, leading=9.5, alignment=TA_CENTER,
                       textColor=colors.black, spaceBefore=3, spaceAfter=10)
abstract_s = ParagraphStyle("abstract", fontName=TS, fontSize=10, leading=12, alignment=TA_JUSTIFY,
                            firstLineIndent=0, spaceAfter=6)
index_s = ParagraphStyle("index", fontName=TS, fontSize=10, leading=12, alignment=TA_JUSTIFY,
                         firstLineIndent=0, spaceAfter=10)

def P(text, style=body_s):
    return Paragraph(text, style)

def S(h):
    return Spacer(1, h)

# ---------- Title block ----------
TITLE_H = 1.7 * inch

def draw_title_block(canvas, doc):
    canvas.saveState()
    y = PAGE_H - 0.55 * inch
    canvas.setFont(TSB, 22)
    canvas.drawCentredString(PAGE_W / 2, y, "Language Model Evaluation with prompt sensitivity quantified")
    y -= 0.42 * inch
    left_x = PAGE_W / 2 - 1.9 * inch
    right_x = PAGE_W / 2 + 1.9 * inch
    canvas.setFont(TSB, 10.5)
    canvas.drawCentredString(left_x, y, "N Nandini, G Sree Sathvik, K Nikhil")
    canvas.drawCentredString(right_x, y, "Dr. K. V. D. Sagar")
    y -= 0.15 * inch
    canvas.setFont(TSI, 9)
    for line in ["Department of Internet of Things",
                 "Koneru Lakshmaiah Educational Foundation",
                 "Vaddeswaram, Andhra Pradesh, India"]:
        canvas.drawCentredString(left_x, y, line)
        y -= 0.12 * inch
    y2 = y + 0.36 * inch
    for line in ["Project Guide, Department of Internet of Things",
                 "Koneru Lakshmaiah Educational Foundation",
                 "Vaddeswaram, Andhra Pradesh, India"]:
        canvas.drawCentredString(right_x, y2, line)
        y2 -= 0.12 * inch
    canvas.restoreState()

# ---------- Frames ----------
# Page 1: two columns below title block
f1L = Frame(LEFT_M, BOT_M, COL_W, COL_H - TITLE_H, id="f1L", leftPadding=0, rightPadding=0,
            topPadding=0, bottomPadding=0)
f1R = Frame(LEFT_M + COL_W + GUTTER, BOT_M, COL_W, COL_H - TITLE_H, id="f1R", leftPadding=0,
            rightPadding=0, topPadding=0, bottomPadding=0)
# Subsequent pages: two columns
fL = Frame(LEFT_M, BOT_M, COL_W, COL_H, id="fL", leftPadding=0, rightPadding=0,
           topPadding=0, bottomPadding=0)
fR = Frame(LEFT_M + COL_W + GUTTER, BOT_M, COL_W, COL_H, id="fR", leftPadding=0, rightPadding=0,
           topPadding=0, bottomPadding=0)

doc = BaseDocTemplate(OUT, pagesize=letter, leftMargin=LEFT_M, rightMargin=RIGHT_M,
                      topMargin=TOP_M, bottomMargin=BOT_M,
                      title="Language Model Evaluation with prompt sensitivity quantified",
                      author="AIML-141")
doc.addPageTemplates([
    PageTemplate(id="first", frames=[f1L, f1R], onPage=draw_title_block,
                autoNextPageTemplate="rest", pagesize=letter),
    PageTemplate(id="rest", frames=[fL, fR], pagesize=letter),
])

story = []

# ---------- Abstract & Index Terms ----------
story.append(Paragraph(
    "<b><i>Abstract&mdash;</i></b> This paper presents AIML-141, a custom evaluation pipeline for "
    "quantifying prompt sensitivity in large language model (LLM) evaluation. Unlike fixed-harness "
    "approaches, the pipeline records full generation provenance, scores responses separately from raw data, "
    "and computes per-model&times;per-prompt accuracy with Wilson 95% confidence intervals, prompt-sensitivity "
    "dispersion, model rankings, and pairwise ranking reversals versus a baseline prompt. A pilot experiment "
    "was run on the GSM8K math-reasoning benchmark (20 questions, fixed seed 42, two models, five versioned "
    "prompts, 200 generation cells). Results show that prompt choice materially affects measured accuracy: "
    "groq_gpt_oss_20b varied across scored prompts (range 0.235), while ollama_gemma3_4b varied "
    "(range 0.247). A share of responses were UNSCORABLE because generation hit the max_tokens limit and was "
    "truncated, so these figures are interpreted as a small-sample pilot with wide confidence intervals rather "
    "than definitive model rankings.", abstract_s))

story.append(Paragraph(
    "<b><i>Index Terms&mdash;</i></b> LLM evaluation, prompt sensitivity, GSM8K, prompt engineering, "
    "evaluation harness, Wilson confidence interval, ranking reversal.", index_s))

# ---------- I. INTRODUCTION ----------
story.append(Paragraph("I. INTRODUCTION", sec_s))
story.append(P(
    "LLM evaluation benchmarks report a single accuracy number per model, but that number can shift with the "
    "wording of the prompt given to the model. AIML-141 addresses this by treating the prompt as an experimental "
    "factor: the same questions are posed under multiple prompt variants, and the sensitivity of measured accuracy "
    "to prompt choice is quantified. The design is informed by the EleutherAI lm-evaluation-harness philosophy but "
    "implemented as a custom pipeline so that prompt provenance, generation settings, scoring outcomes, and "
    "sensitivity statistics are all recorded and reproducible."))
story.append(P(
    "Objectives: (O1) dataset loading and deterministic sampling; (O2) multi-provider LLM invocation with full "
    "provenance; (O3) versioned prompt templates; (O4) answer evaluation separate from raw responses; "
    "(O5) prompt-sensitivity analysis with uncertainty intervals."))

# ---------- II. PROBLEM STATEMENT ----------
story.append(Paragraph("II. PROBLEM STATEMENT", sec_s))
story.append(P(
    "Single-prompt accuracy reporting conflates model capability with prompt wording. There is no standardized "
    "quantification of how much measured accuracy shifts across prompt formulations, nor any accounting for "
    "truncated or unscorable responses. This work isolates prompt choice as an experimental factor and reports "
    "sensitivity metrics alongside raw accuracy."))

# ---------- III. OBJECTIVES ----------
story.append(Paragraph("III. OBJECTIVES", sec_s))
story.append(P(
    "The objectives are: (1) build a reproducible pipeline for multi-prompt LLM evaluation on GSM8K; "
    "(2) record full generation provenance; (3) score responses separately from raw data; (4) quantify prompt "
    "sensitivity with uncertainty intervals; (5) detect model ranking reversals across prompts."))

# ---------- IV. RELATED WORK ----------
story.append(Paragraph("IV. RELATED WORK", sec_s))
story.append(P(
    "The EleutherAI lm-evaluation-harness provides standardized task definitions and few-shot prompting. "
    "Prior work on prompt sensitivity reports variance across prompt variants but rarely separates unscorable "
    "cells from incorrect ones. AIML-141 extends this by recording provenance and treating truncation as "
    "UNSCORABLE rather than incorrect."))

# ---------- V. METHODOLOGY ----------
story.append(Paragraph("V. METHODOLOGY", sec_s))
story.append(Paragraph("A. Dataset", subsec_s))
story.append(P(
    "Benchmark: GSM8K (grade-school math word problems), test split. Deterministic sampling: n = 20 questions, "
    "seed = 42, manifest gsm8k_test_n20_seed42_625ffce2ac9562b8.json. Task type: math_reasoning. Reference "
    "answers are the gold numeric value extracted from the GSM8K solution (value after ####)."))

story.append(Paragraph("B. Models", subsec_s))
story.append(P(
    "Two models invoked through a unified adapter with real responses only: groq_gpt_oss_20b "
    "(openai/gpt-oss-20b via Groq, temperature 0, top_p 1) and ollama_gemma3_4b (gemma3:4b via local Ollama at "
    "http://127.0.0.1:11434/v1, temperature 0, top_p 1). Generation settings frozen: temperature = 0, "
    "top_p = 1, max_tokens = 256."))

story.append(Paragraph("C. Prompts", subsec_s))
story.append(P(
    "Five versioned prompt templates (v1), applied identically across models and questions: P0_BASE (baseline), "
    "P1_REPHRASE (rephrased), P2_STRUCTURED (Given/Steps/Final answer layout), P3_COT_CUE (step-by-step "
    "reasoning cue), P4_OUTPUT_FORMAT (constrains final-answer presentation). Task content held constant; only "
    "framing and format instructions vary."))

story.append(Paragraph("D. Evaluation methodology", subsec_s))
story.append(P(
    "Each generated answer scored against the GSM8K gold answer. Outcomes: CORRECT (extracted == gold, score 1.0), "
    "INCORRECT (extracted != gold, score 0.0), UNSCORABLE (no usable answer or truncated, score null, excluded "
    "from accuracy denominator). Raw results (results.jsonl) are never modified; evaluations written separately. "
    "Responses cut off by max_tokens (finish_reason: length) are scored UNSCORABLE (truncated_response)."))

story.append(Paragraph("E. Sensitivity analysis", subsec_s))
story.append(P(
    "For each model x prompt cell with at least one scored response, accuracy = CORRECT / (CORRECT + INCORRECT), "
    "with Wilson score 95% CI. Prompt sensitivity per model summarized by mean, variance, SD, min, max, range "
    "across the five scored prompt accuracies. Model rankings per prompt compared against baseline P0_BASE to "
    "detect pairwise ranking reversals; Kendall tau and Spearman rho reported descriptively."))

# Fig. 1
story.append(S(4))
story.append(Paragraph("Fig. 1. System Block Diagram", subsec_s))
fig_w, fig_h = get_image_size(os.path.join(CHARTS, "fig_1_block_diagram.png"), COL_W)
story.append(Image(os.path.join(CHARTS, "fig_1_block_diagram.png"), width=fig_w, height=fig_h))
story.append(Paragraph(
    "Fig. 1. System block diagram of the AIML-141 prompt-sensitivity evaluation workflow: deterministic GSM8K "
    "sampling (n = 20, seed = 42) + versioned prompts (P0-P4) -> unified Groq/Ollama adapter "
    "(temp = 0, top_p = 1, max_tokens = 256) -> immutable raw log (results.jsonl) -> decoupled answer extraction "
    "& scoring (CORRECT / INCORRECT / UNSCORABLE) -> statistical prompt-sensitivity & ranking reversal analysis.",
    cap_s))

# ---------- VI. EXPERIMENTAL SETUP ----------
story.append(Paragraph("VI. EXPERIMENTAL SETUP", sec_s))
story.append(P(
    "Two models (groq_gpt_oss_20b via Groq, ollama_gemma3_4b via local Ollama), 5 prompts, 20 questions = "
    "200 cells. All generations completed with 0 errors. groq latency avg ~767 ms/cell; ollama_gemma3_4b avg "
    "~14647 ms/cell (local CPU inference). Companion run (run_2026-11-16T07-15-42Z_a09c48fa7652) added "
    "ollama_qwen3_4b (300 cells) but remains unevaluated."))

# ---------- VII. RESULTS AND ANALYSIS ----------
story.append(Paragraph("VII. RESULTS AND ANALYSIS", sec_s))
story.append(P(
    "Table I presents per-cell counts, scored accuracy, and 95% Wilson CIs. Table II presents dispersion "
    "metrics across the five prompts. Table III presents ranking reversals versus baseline P0_BASE."))

# --- Table I ---
story.append(S(6))
story.append(Paragraph("TABLE I", subsec_s))
bmp = eval_sum["by_model_prompt"]
acc_rows = [["Model", "Prompt", "Tot", "Corr", "Inc", "Unsc", "Scrd", "Acc", "95% CI"]]
for model in ["groq_gpt_oss_20b", "ollama_gemma3_4b"]:
    for pid in ["P0_BASE","P1_REPHRASE","P2_STRUCTURED","P3_COT_CUE","P4_OUTPUT_FORMAT"]:
        cell = bmp[model][pid]
        ci = analysis["per_model_prompt_metrics"][model][pid]["accuracy_ci95"]
        ci_txt = f"[{ci['low']:.2f},{ci['high']:.2f}]" if ci else "n/a"
        acc_rows.append([
            model.replace("_"," "), pid,
            str(cell["total"]), str(cell["CORRECT"]), str(cell["INCORRECT"]),
            str(cell["UNSCORABLE"]), str(cell["scored"]),
            f"{cell['accuracy']:.3f}", ci_txt,
        ])
t_acc = Table(acc_rows, colWidths=[0.62*inch, 0.52*inch, 0.22*inch, 0.25*inch, 0.22*inch, 0.28*inch, 0.25*inch, 0.28*inch, 0.62*inch])
t_acc.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#d9d9d9")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.black),
    ("FONTNAME", (0,0), (-1,0), TSB),
    ("FONTSIZE", (0,0), (-1,-1), 7),
    ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#888888")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f2f2f2")]),
    ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("TOPPADDING", (0,0), (-1,-1), 2), ("BOTTOMPADDING", (0,0), (-1,-1), 2),
    ("FONTNAME", (0,1), (0,-1), TSB),
    ("ALIGN", (2,1), (-1,-1), "CENTER"),
]))
story.append(t_acc)
story.append(Paragraph("TABLE I. Per-cell counts, scored accuracy, and 95% Wilson CIs. Denominator = scored cells only.", cap_s))

# --- Table II ---
story.append(S(6))
story.append(Paragraph("TABLE II", subsec_s))
sens_rows = [["Model", "Mean", "Var", "SD", "Min", "Max", "Range", "Base (P0)"]]
for model in ["groq_gpt_oss_20b", "ollama_gemma3_4b"]:
    s = analysis["per_model_sensitivity"][model]
    sm = s["summary_across_prompts"]
    sens_rows.append([
        model.replace("_"," "),
        f"{sm['mean']:.3f}", f"{sm['variance']:.5f}", f"{sm['std']:.3f}",
        f"{sm['min']:.3f}", f"{sm['max']:.3f}", f"{sm['range']:.3f}",
        f"{s['baseline_accuracy']:.3f}",
    ])
t_sens = Table(sens_rows, colWidths=[0.72*inch, 0.36*inch, 0.4*inch, 0.34*inch, 0.34*inch, 0.34*inch, 0.36*inch, 0.42*inch])
t_sens.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#d9d9d9")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.black),
    ("FONTNAME", (0,0), (-1,0), TSB),
    ("FONTSIZE", (0,0), (-1,-1), 7.5),
    ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#888888")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f2f2f2")]),
    ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("TOPPADDING", (0,0), (-1,-1), 2), ("BOTTOMPADDING", (0,0), (-1,-1), 2),
    ("FONTNAME", (0,1), (0,-1), TSB),
    ("ALIGN", (1,1), (-1,-1), "CENTER"),
]))
story.append(t_sens)
story.append(Paragraph("TABLE II. Prompt-sensitivity dispersion across the five prompts (scored cells only).", cap_s))

# --- Fig. 2 (Chart 1) ---
story.append(S(6))
story.append(Paragraph("Fig. 2", subsec_s))
chart1_w, chart1_h = get_image_size(os.path.join(CHARTS, "chart_1_grouped_bar_accuracy.png"), COL_W)
story.append(Image(os.path.join(CHARTS, "chart_1_grouped_bar_accuracy.png"), width=chart1_w, height=chart1_h))
story.append(Paragraph(
    "Fig. 2. Measured accuracy per model across the five versioned prompts. Both models peak at "
    "P4_OUTPUT_FORMAT and decline at P2_STRUCTURED, demonstrating that prompt formulation materially "
    "shifts measured accuracy.", cap_s))

# --- Table III ---
story.append(S(6))
story.append(Paragraph("TABLE III", subsec_s))
rev_rows = [["Prompt vs P0", "Ranking (best->worst)", "Reversals", "tau", "rho"]]
for r in analysis["ranking_reversals_vs_baseline"]:
    order = " > ".join(m.replace("_"," ") for m in r["order"])
    kt = r["kendall_tau_vs_baseline"]["tau"]
    sp = r["spearman_rho_vs_baseline"]["rho"]
    rev_rows.append([
        r["prompt"], order,
        str(r["pairwise_reversals_count"]),
        f"{kt:.2f}", f"{sp:.2f}",
    ])
t_rev = Table(rev_rows, colWidths=[0.75*inch, 1.35*inch, 0.5*inch, 0.38*inch, 0.38*inch])
t_rev.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#d9d9d9")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.black),
    ("FONTNAME", (0,0), (-1,0), TSB),
    ("FONTSIZE", (0,0), (-1,-1), 7.5),
    ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#888888")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f2f2f2")]),
    ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("TOPPADDING", (0,0), (-1,-1), 2), ("BOTTOMPADDING", (0,0), (-1,-1), 2),
    ("FONTNAME", (0,1), (0,-1), TSB),
    ("ALIGN", (2,1), (-1,-1), "CENTER"),
]))
story.append(t_rev)
story.append(Paragraph("TABLE III. Ranking reversals versus baseline P0_BASE. P2_STRUCTURED flips the groq/gemma3 "
                       "ordering versus baseline; with two models the correlation statistics are unstable.", cap_s))

# --- Fig. 3 (Chart 4) ---
story.append(S(6))
story.append(Paragraph("Fig. 3", subsec_s))
chart4_w, chart4_h = get_image_size(os.path.join(CHARTS, "chart_4_stacked_bar_outcomes.png"), COL_W)
story.append(Image(os.path.join(CHARTS, "chart_4_stacked_bar_outcomes.png"), width=chart4_w, height=chart4_h))
story.append(Paragraph(
    "Fig. 3. Cell-level outcome distribution across all 200 generation cells (20 questions x 5 prompts "
    "x 2 models). UNSCORABLE cells (finish_reason: length) are excluded from accuracy denominators.", cap_s))

# Outcome summary
story.append(P(
    "Outcome distribution: CORRECT = 154 (77.0%), INCORRECT = 29 (14.5%), UNSCORABLE = 17 (8.5%), "
    "scored = 183. Accuracy (scored) = 0.842 overall."))

# ---------- VIII. DISCUSSION ----------
story.append(Paragraph("VIII. DISCUSSION", sec_s))
story.append(P(
    "Prompt sensitivity is real but small-sample. Both models changed measured accuracy across prompts "
    "(groq: range 0.235; gemma3: range 0.247). The direction even reversed between models for some prompts, so a "
    "single prompt can change which model \"wins\"."))
story.append(P(
    "Truncation dominates unscorability. 17 of 200 cells (8.5%) were UNSCORABLE because generation hit "
    "max_tokens = 512 and was cut mid-reasoning. These are correctly UNSCORABLE rather than mis-scored as "
    "INCORRECT from partial-step numbers."))
story.append(P(
    "Wide confidence intervals. With as few as 17-20 scored cells per cell, Wilson intervals are very wide. "
    "Point estimates should not be over-interpreted."))
story.append(P(
    "Unstable rankings. With only two models, Spearman/Kendall are +/-1.0 by construction for any swap, and "
    "p-values are 1.0. At least three-five models are needed for stable ranking statistics."))

# ---------- IX. LIMITATIONS ----------
story.append(Paragraph("IX. LIMITATIONS", sec_s))
story.append(P(
    "Pilot scope: n = 20 GSM8K questions, seed 42, math_reasoning only, one dataset. Results generalize to this "
    "pilot cell, not to GSM8K overall or to other tasks. Companion run (run_2026-11-16T07-15-42Z_a09c48fa7652) "
    "added ollama_qwen3_4b (300 cells) but remains unevaluated at report time."))

# ---------- X. CONCLUSION AND FUTURE WORK ----------
story.append(Paragraph("X. CONCLUSION AND FUTURE WORK", sec_s))
story.append(P(
    "The AIML-141 pipeline successfully records provenance, scores responses separately from raw data, and "
    "quantifies prompt sensitivity with uncertainty. The pilot demonstrates that prompt formulation changes "
    "measured LLM accuracy and that tight token budgets produce unscorable cells - both are reportable, "
    "sensitivity-aware findings. Recommended next steps: evaluate/analyze the qwen3 companion run, rerun "
    "truncated cells at higher max_tokens, add more models for stable ranking statistics, and proceed to "
    "Stage 9 (persistence/reproducibility hardening) and Stage 10 (exportable report artifacts)."))

# ---------- REFERENCES ----------
story.append(Paragraph("REFERENCES", sec_s))
refs = [
    "[1] E. Beeching et al., \"Open LLM Leaderboard,\" Hugging Face, 2023.",
    "[2] K. Cobbe et al., \"Training Verifiers to Solve Math Word Problems,\" arXiv:2110.14168, 2021.",
    "[3] L. Gao et al., \"A Framework for Few-Shot Language Model Evaluation,\" GitHub, 2021.",
    "[4] A. Wang et al., \"SuperGLUE: A Stickier Benchmark for General-Purpose Language Understanding Systems,\" "
    "NeurIPS, 2019.",
]
for ref in refs:
    story.append(P(ref, body_s))

# ---------- APPENDIX ----------
story.append(Paragraph("APPENDIX. RUN METADATA", sec_s))
app_rows = [
    ["Field", "Value"],
    ["Analyzed run", "run_2026-11-27T11-51-04Z_44e3e4ed793e"],
    ["Dataset / manifest", "GSM8K test / gsm8k_test_n20_seed42_625ffce2ac9562b8"],
    ["Questions", "20 (seed 42)"],
    ["Models", "groq_gpt_oss_20b (openai/gpt-oss-20b via Groq); ollama_gemma3_4b (gemma3:4b via local Ollama)"],
    ["Prompts", "P0_BASE, P1_REPHRASE, P2_STRUCTURED, P3_COT_CUE, P4_OUTPUT_FORMAT (all v1)"],
    ["Generation params", "temperature=0, top_p=1, max_tokens=512 (updated from 256)"],
    ["Planned / completed cells", "200 / 200 (0 errors)"],
    ["Evaluated at", "2026-11-27T12:20:37+00:00"],
    ["Analyzed at", "2026-11-27T12:21:00+00:00"],
    ["Evaluation rows", "200"],
    ["Outcome counts", "CORRECT=154, INCORRECT=29, UNSCORABLE=17"],
    ["Artifacts", "data/experiments/, data/evaluations/, data/analysis/, reports/ under D:\\CAPSTONE\\prompt_sensitivity"],
]
t_app = Table(app_rows, colWidths=[1.3*inch, 2.0*inch])
t_app.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#d9d9d9")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.black),
    ("FONTNAME", (0,0), (-1,0), TSB),
    ("FONTSIZE", (0,0), (-1,-1), 7.5),
    ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#888888")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f2f2f2")]),
    ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("FONTNAME", (0,1), (0,-1), TSB),
    ("TOPPADDING", (0,0), (-1,-1), 2), ("BOTTOMPADDING", (0,0), (-1,-1), 2),
]))
story.append(t_app)
story.append(Paragraph("Table A1. Run metadata. All responses are real LLM outputs; no mocked research data is used.", cap_s))

doc.build(story)
print("PDF written to", OUT)
print("Pages:", len(doc.pageTemplates))
