#!/usr/bin/env python3
"""Generate research-standard results section PDF with charts 1 and 4 integrated."""
import csv, os
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT, TA_CENTER
from reportlab.platypus import (
    BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table, TableStyle,
    Image, HRFlowable, KeepTogether
)
from PIL import Image as PILImage

ROOT = r"D:\CAPSTONE\prompt_sensitivity"
OUT = os.path.join(ROOT, "reports", "AIML141_Results_Section.pdf")
CHARTS = os.path.join(ROOT, "reports", "charts")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

# ---------- Load chart dimensions ----------
def get_image_size(path, max_width_inches=6.5):
    with PILImage.open(path) as img:
        w, h = img.size
    aspect = h / w
    w_in = max_width_inches
    h_in = w_in * aspect
    return w_in * inch, h_in * inch

# ---------- Styles ----------
styles = getSampleStyleSheet()
title_s = ParagraphStyle("title", parent=styles["Title"], fontSize=16, leading=20,
                         alignment=TA_CENTER, textColor=colors.HexColor("#1a3a5c"), spaceAfter=2)
subtitle_s = ParagraphStyle("subtitle", parent=styles["Normal"], fontSize=10.5,
                            alignment=TA_CENTER, textColor=colors.HexColor("#555555"), spaceAfter=8)
h1 = ParagraphStyle("h1", parent=styles["Heading1"], fontSize=13, leading=16,
                    textColor=colors.HexColor("#1a3a5c"), spaceBefore=14, spaceAfter=6)
h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=11, leading=14,
                    textColor=colors.HexColor("#2e5a88"), spaceBefore=10, spaceAfter=4)
body = ParagraphStyle("body", parent=styles["Normal"], fontSize=9.5, leading=13,
                      alignment=TA_JUSTIFY, spaceAfter=6)
caption = ParagraphStyle("caption", parent=styles["Normal"], fontSize=8.5, leading=11,
                         alignment=TA_CENTER, textColor=colors.HexColor("#666666"), spaceBefore=2, spaceAfter=8)
table_header = ParagraphStyle("th", parent=styles["Normal"], fontSize=8, leading=10,
                              textColor=colors.white, alignment=TA_CENTER)
table_cell = ParagraphStyle("tc", parent=styles["Normal"], fontSize=8, leading=10,
                            alignment=TA_CENTER)

def P(text, style=body):
    return Paragraph(text, style)

def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#888888"))
    canvas.drawString(0.75*inch, 0.5*inch, "AIML-141  Results Section  Prompt Sensitivity Evaluation")
    canvas.drawRightString(letter[0]-0.75*inch, 0.5*inch, f"Page {doc.page}")
    canvas.setStrokeColor(colors.HexColor("#cccccc"))
    canvas.setLineWidth(0.5)
    canvas.line(0.75*inch, 0.65*inch, letter[0]-0.75*inch, 0.65*inch)
    canvas.restoreState()

doc = BaseDocTemplate(OUT, pagesize=letter, leftMargin=0.75*inch, rightMargin=0.75*inch,
                      topMargin=0.7*inch, bottomMargin=0.85*inch,
                      title="AIML-141 Results Section",
                      author="Kilo / AIML-141 Capstone")
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
doc.addPageTemplates([PageTemplate(id="pt", frames=[frame], onPage=header_footer)])

story = []

# ---------- Title ----------
story.append(P("Results", h1))
story.append(P("Prompt Sensitivity Evaluation &mdash; GSM8K Pilot (n=20, seed=42)", subtitle_s))
story.append(P(
    "Run ID: <code>run_2026-11-27T11-51-04Z_44e3e4ed793e</code> &nbsp;|&nbsp; Models: groq_gpt_oss_20b, ollama_gemma3_4b &nbsp;|&nbsp; "
    "Prompts: P0&ndash;P4 (v1) &nbsp;|&nbsp; Generation: temperature=0, top_p=1, max_tokens=512", body))
story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#1a3a5c"), spaceBefore=6, spaceAfter=10))

# ---------- Chart 1: Grouped bar ----------
story.append(P("3.1 Prompt Sensitivity: Accuracy by Model x Prompt", h2))
chart1_w, chart1_h = get_image_size(os.path.join(CHARTS, "chart_1_grouped_bar_accuracy.png"))
story.append(Image(os.path.join(CHARTS, "chart_1_grouped_bar_accuracy.png"), width=chart1_w, height=chart1_h))
story.append(P("Figure 1. Measured accuracy per model across the five versioned prompts. "
               "Both models peak at P4_OUTPUT_FORMAT and decline at P2_STRUCTURED, demonstrating that prompt formulation "
               "materially shifts measured accuracy. groq_gpt_oss_20b: range 0.235; ollama_gemma3_4b: range 0.247.", caption))

# ---------- Chart 4: Stacked bar ----------
story.append(P("3.2 Outcome Stack: CORRECT / INCORRECT / UNSCORABLE by Prompt and Model", h2))
chart4_w, chart4_h = get_image_size(os.path.join(CHARTS, "chart_4_stacked_bar_outcomes.png"))
story.append(Image(os.path.join(CHARTS, "chart_4_stacked_bar_outcomes.png"), width=chart4_w, height=chart4_h))
story.append(P("Figure 2. Cell-level outcome distribution across all 200 generation cells (20 questions x 5 prompts x 2 models). "
               "UNSCORABLE cells (finish_reason: length) are excluded from accuracy denominators.", caption))

# ---------- Results tables ----------
story.append(P("3.3 Accuracy by Model x Prompt (Scored Cells)", h2))

# Read model-prompt summary
mp_rows = []
with open(os.path.join(ROOT, "reports", "results_model_prompt_summary.csv"), newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for r in reader:
        mp_rows.append(r)

data = [[Paragraph("Model", table_header), Paragraph("Prompt", table_header),
         Paragraph("Total", table_header), Paragraph("Correct", table_header),
         Paragraph("Incorrect", table_header), Paragraph("Unscorable", table_header),
         Paragraph("Scorable", table_header), Paragraph("Accuracy", table_header)]]
for r in mp_rows:
    data.append([Paragraph(r["model_type"].replace("_", " "), table_cell),
                 Paragraph(r["prompt_type"], table_cell),
                 Paragraph(r["total_cells"], table_cell),
                 Paragraph(r["correct"], table_cell),
                 Paragraph(r["incorrect"], table_cell),
                 Paragraph(r["unscorable"], table_cell),
                 Paragraph(r["scorable"], table_cell),
                 Paragraph(r["accuracy_scored"], table_cell)])

t = Table(data, colWidths=[1.35*inch, 0.9*inch, 0.5*inch, 0.55*inch, 0.62*inch, 0.72*inch, 0.55*inch, 0.72*inch])
t.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a3a5c")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE", (0,0), (-1,-1), 7.5),
    ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#bbbbbb")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#eef3f8")]),
    ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("TOPPADDING", (0,0), (-1,-1), 2.5), ("BOTTOMPADDING", (0,0), (-1,-1), 2.5),
    ("FONTNAME", (0,1), (0,-1), "Helvetica-Bold"),
    ("ALIGN", (2,1), (-1,-1), "CENTER"),
]))
story.append(t)
story.append(P("Table 1. Per-cell accuracy with counts. Denominator = scored cells (CORRECT + INCORRECT); UNSCORABLE excluded.", caption))

# ---------- Model summary ----------
story.append(P("3.4 Model-Level Summary", h2))
model_rows = []
with open(os.path.join(ROOT, "reports", "results_model_summary.csv"), newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for r in reader:
        model_rows.append(r)

data2 = [[Paragraph("Model", table_header), Paragraph("Total", table_header),
          Paragraph("Correct", table_header), Paragraph("Incorrect", table_header),
          Paragraph("Unscorable", table_header), Paragraph("Scorable", table_header),
          Paragraph("Accuracy", table_header)]]
for r in model_rows:
    data2.append([Paragraph(r["model_type"].replace("_", " "), table_cell),
                  Paragraph(r["total_cells"], table_cell),
                  Paragraph(r["correct"], table_cell),
                  Paragraph(r["incorrect"], table_cell),
                  Paragraph(r["unscorable"], table_cell),
                  Paragraph(r["scorable"], table_cell),
                  Paragraph(r["accuracy_scored"], table_cell)])

t2 = Table(data2, colWidths=[1.8*inch, 0.6*inch, 0.7*inch, 0.75*inch, 0.75*inch, 0.7*inch, 0.85*inch])
t2.setStyle(TableStyle([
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
story.append(t2)
story.append(P("Table 2. Aggregate model-level results across all five prompts.", caption))

# ---------- Outcome summary ----------
story.append(P("3.5 Overall Outcome Distribution", h2))
outcome_rows = []
with open(os.path.join(ROOT, "reports", "results_outcome_summary.csv"), newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for r in reader:
        outcome_rows.append(r)

data3 = [[Paragraph("Metric", table_header), Paragraph("Value", table_header), Paragraph("Share", table_header)]]
for r in outcome_rows:
    data3.append([Paragraph(r["metric"], table_cell), Paragraph(r["value"], table_cell), Paragraph(r["share_of_total"], table_cell)])

t3 = Table(data3, colWidths=[2.2*inch, 1.0*inch, 1.2*inch])
t3.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a3a5c")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTSIZE", (0,0), (-1,-1), 8),
    ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#bbbbbb")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#eef3f8")]),
    ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("TOPPADDING", (0,0), (-1,-1), 2.5), ("BOTTOMPADDING", (0,0), (-1,-1), 2.5),
    ("FONTNAME", (0,1), (0,-1), "Helvetica-Bold"),
    ("ALIGN", (1,1), (2,-1), "CENTER"),
]))
story.append(t3)
story.append(P("Table 3. Aggregate outcome counts across all 200 cells.", caption))

doc.build(story)
print("PDF written to", OUT)
