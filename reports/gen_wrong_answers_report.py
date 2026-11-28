#!/usr/bin/env python3
"""Minimal explainable PDF: question, prompt type, model type, model answer (full reply), ground truth, where wrong."""
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
import json, os

ROOT = r"D:\CAPSTONE\prompt_sensitivity"
RUN_ID = "run_2026-11-27T11-51-04Z_44e3e4ed793e"
OUT = os.path.join(ROOT, "reports", "AIML141_Model_Wrong_Answers_Report.pdf")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

# Prompt templates (structure) for each prompt type
PROMPT_TEMPLATES = {
    "P0_BASE": "Solve the following problem.\n\nProblem: {question}\n\nAnswer:",
    "P1_REPHRASE": "Please work out the answer to this problem.\n\nProblem: {question}\n\nProvide your answer:",
    "P2_STRUCTURED": "Solve the following problem carefully.\n\nProblem: {question}\n\nRespond in this structure:\n1. Given\n2. Steps\n3. Final answer",
    "P3_COT_CUE": "Solve the following problem. Think step by step before giving the final answer.\n\nProblem: {question}\n\nReasoning and final answer:",
    "P4_OUTPUT_FORMAT": "Solve the following problem.\n\nProblem: {question}\n\nShow your work briefly, then end with a line exactly in this form:\nFinal answer: <answer>",
}

eval_rows = [json.loads(l) for l in open(
    os.path.join(ROOT, "data", "evaluations", RUN_ID, "evaluation.jsonl"),
    encoding="utf-8")]

GENUINE_FAILURES = {
    ("gsm8k_test_1252", "P2_STRUCTURED", "ollama_gemma3_4b"):
        "Misread 'Helmets = Footballs / 2' as Footballs = Helmets/2 = 10, when it means Footballs = Helmets x 2 = 40.",
    ("gsm8k_test_618", "P2_STRUCTURED", "ollama_gemma3_4b"):
        "Double-subtracted administrators when computing students.",
    ("gsm8k_test_608", "P1_REPHRASE", "ollama_gemma3_4b"):
        "Computed money short (-$2.50) instead of the quantity asked (gold = 8).",
    ("gsm8k_test_608", "P2_STRUCTURED", "ollama_gemma3_4b"):
        "Invented 6% sales tax not in problem (tax is included).",
    ("gsm8k_test_608", "P4_OUTPUT_FORMAT", "ollama_gemma3_4b"):
        "Invented 8% sales tax not in problem (tax is included).",
    ("gsm8k_test_237", "P3_COT_CUE", "ollama_gemma3_4b"):
        "Misread 'tripled' as +3x then re-added original ($120), instead of final = 3x ($90).",
    ("gsm8k_test_616", "P2_STRUCTURED", "ollama_gemma3_4b"):
        "Double-counted Week 1 height (added 3 to doubled 6 = 9, then +4 = 13 instead of 10).",
    ("gsm8k_test_672", "P1_REPHRASE", "ollama_gemma3_4b"):
        "Answered total good days (6) instead of remaining good days (2).",
    ("gsm8k_test_672", "P2_STRUCTURED", "ollama_gemma3_4b"):
        "Added new good days to remaining instead of computing remaining (2).",
    ("gsm8k_test_672", "P3_COT_CUE", "ollama_gemma3_4b"):
        "Counted all good days (15) instead of remaining good days (2).",
}

wrong = []
for r in eval_rows:
    ev = r["evaluation"]
    if ev.get("outcome") != "INCORRECT":
        continue
    key = (r.get("question_id"), r.get("prompt_id"), r.get("model_id"))
    if key not in GENUINE_FAILURES:
        continue
    ref = r.get("reference_answer") or {}
    gold = ref.get("gold") if isinstance(ref, dict) else None
    question_text = ref.get("raw", "") if isinstance(ref, dict) else ""
    wrong.append({
        "question_id": r.get("question_id"),
        "prompt_id": r.get("prompt_id"),
        "model_id": r.get("model_id"),
        "gold": gold,
        "extracted": ev.get("extracted_answer"),
        "text": r.get("original_text") or "",
        "explanation": GENUINE_FAILURES[key],
        "question_text": question_text,
    })

styles = getSampleStyleSheet()
title_s = ParagraphStyle("title", parent=styles["Title"], fontSize=14, leading=18,
                         alignment=TA_CENTER, textColor=colors.HexColor("#1a3a5c"), spaceAfter=2)
body = ParagraphStyle("body", parent=styles["Normal"], fontSize=8.5, leading=11,
                      alignment=TA_LEFT, spaceAfter=3)
caption = ParagraphStyle("caption", parent=styles["Normal"], fontSize=8, leading=10,
                         alignment=TA_LEFT, textColor=colors.HexColor("#666666"), spaceBefore=2, spaceAfter=6)

def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#888888"))
    canvas.drawString(0.7*inch, 0.5*inch, "AIML-141  Model Wrong Answers  (Explainable)")
    canvas.drawRightString(letter[0]-0.7*inch, 0.5*inch, f"Page {doc.page}")
    canvas.setStrokeColor(colors.HexColor("#cccccc"))
    canvas.setLineWidth(0.5)
    canvas.line(0.7*inch, 0.65*inch, letter[0]-0.7*inch, 0.65*inch)
    canvas.restoreState()

doc = BaseDocTemplate(OUT, pagesize=letter, leftMargin=0.7*inch, rightMargin=0.7*inch,
                      topMargin=0.7*inch, bottomMargin=0.85*inch,
                      title="AIML-141 Model Wrong Answers",
                      author="Kilo / AIML-141 Capstone")
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
doc.addPageTemplates([PageTemplate(id="pt", frames=[frame], onPage=header_footer)])

story = []
story.append(Paragraph("AIML-141 &mdash; Model Wrong Answers (Explainable)", title_s))
story.append(Paragraph(f"Run: {RUN_ID} &nbsp;|&nbsp; GSM8K test &nbsp;|&nbsp; 10 genuine wrong answers (ollama_gemma3_4b only)", body))
story.append(Spacer(1, 6))

for i, w in enumerate(wrong, 1):
    esc_text = w["text"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    block = [
        Paragraph(f"<b>Case {i}</b>", body),
        Paragraph(f"<b>Question:</b> {w['question_id']}", body),
        Paragraph(f"<b>Question text:</b>", body),
        Paragraph(f"<font face='Courier' size='7'>{w['question_text'].replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')}</font>", body),
        Paragraph(f"<b>Prompt type:</b> {w['prompt_id']}", body),
        Paragraph(f"<b>Prompt structure:</b>", body),
        Paragraph(f"<font face='Courier' size='7'>{PROMPT_TEMPLATES.get(w['prompt_id'], '').replace('{question}', '[QUESTION]')}</font>", body),
        Paragraph(f"<b>Model type:</b> {w['model_id'].replace('_', ' ')}", body),
        Paragraph(f"<b>Model answer (full reply):</b>", body),
        Paragraph(f"<font face='Courier' size='7'>{esc_text}</font>", body),
        Paragraph(f"<b>Model extracted answer:</b> {w['extracted']}", body),
        Paragraph(f"<b>Ground truth:</b> {w['gold']}", body),
        Paragraph(f"<b>Where it's wrong:</b> {w['explanation']}", body),
        Spacer(1, 10),
        HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cccccc"), spaceBefore=2, spaceAfter=6),
    ]
    story.extend(block)

doc.build(story)
print("PDF written to", OUT)
