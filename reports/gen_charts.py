#!/usr/bin/env python3
"""Generate clean, neat research-standard charts for AIML-141 GSM8K results section."""
import csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

ROOT = r"D:\CAPSTONE\prompt_sensitivity"
OUT_DIR = os.path.join(ROOT, "reports", "charts")
os.makedirs(OUT_DIR, exist_ok=True)

# Clean research palette
COLOR_CORRECT   = "#2e7d32"
COLOR_INCORRECT = "#c62828"
COLOR_UNSCORABLE = "#f9a825"
COLOR_MODEL1    = "#1f6feb"  # blue - groq
COLOR_MODEL2    = "#9c27b0"  # purple - gemma3

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.edgecolor": "#333333",
    "axes.linewidth": 0.8,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.5,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "figure.autolayout": False,
})

# ---------- Read cell-level data ----------
rows = []
with open(os.path.join(ROOT, "reports", "results_cell_level.csv"), newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for r in reader:
        rows.append(r)

models = ["groq_gpt_oss_20b", "ollama_gemma3_4b"]
prompts = ["P0_BASE", "P1_REPHRASE", "P2_STRUCTURED", "P3_COT_CUE", "P4_OUTPUT_FORMAT"]

def get_acc(p, m):
    subset = [r for r in rows if r["prompt_type"] == p and r["model_type"] == m]
    scored = sum(1 for r in subset if r["scorable"] == "Yes")
    correct = sum(1 for r in subset if r["correct"] == "Yes")
    return correct / scored if scored else 0

def get_counts(p, m):
    subset = [r for r in rows if r["prompt_type"] == p and r["model_type"] == m]
    c = sum(1 for r in subset if r["correct"] == "Yes")
    ic = sum(1 for r in subset if r["wrong"] == "Yes")
    u = sum(1 for r in subset if r["outcome"] == "UNSCORABLE")
    return c, ic, u

# ============================================================
# CHART 1: Grouped bar - accuracy by model x prompt
# ============================================================
fig, ax = plt.subplots(figsize=(9, 4.4))
x = np.arange(len(prompts))
width = 0.36
accs1 = [get_acc(p, models[0]) for p in prompts]
accs2 = [get_acc(p, models[1]) for p in prompts]

bars1 = ax.bar(x - width/2, accs1, width, label=models[0].replace("_", " "),
               color=COLOR_MODEL1, edgecolor="white", linewidth=0.6, zorder=3)
bars2 = ax.bar(x + width/2, accs2, width, label=models[1].replace("_", " "),
               color=COLOR_MODEL2, edgecolor="white", linewidth=0.6, zorder=3)

for bars in (bars1, bars2):
    for b in bars:
        h = b.get_height()
        ax.text(b.get_x() + b.get_width()/2, h + 0.02, f"{h:.2f}",
                ha="center", va="bottom", fontsize=9, fontweight="bold")

ax.set_xticks(x); ax.set_xticklabels(prompts, fontsize=10)
ax.set_ylabel("Accuracy (scored cells)", fontsize=10.5)
ax.set_ylim(0, 1.25)
# Title via figure suptitle at very top; legend at bottom outside to avoid all overlap
fig.suptitle("Prompt Sensitivity: Accuracy by Model x Prompt\nGSM8K pilot (n=20 per cell)", fontsize=13, fontweight="bold", y=0.96)
fig.legend(loc="lower center", bbox_to_anchor=(0.5, -0.08), ncol=2,
           fontsize=9.5, frameon=False, columnspacing=1.5)
ax.grid(axis="y", alpha=0.25, linestyle="--", zorder=0)
ax.spines[["top", "right"]].set_visible(False)
ax.set_axisbelow(True)
plt.subplots_adjust(top=0.78, bottom=0.20, left=0.10, right=0.95)
plt.savefig(os.path.join(OUT_DIR, "chart_1_grouped_bar_accuracy.png"), bbox_inches="tight", facecolor="white")
plt.close()

# ============================================================
# CHART 2: Heatmap - accuracy grid
# ============================================================
acc_matrix = np.zeros((len(prompts), len(models)))
for i, p in enumerate(prompts):
    for j, m in enumerate(models):
        acc_matrix[i, j] = get_acc(p, m)

fig, ax = plt.subplots(figsize=(6.2, 3.6))
im = ax.imshow(acc_matrix, cmap="RdYlGn", vmin=0.6, vmax=1.0, aspect="auto")
ax.set_xticks(range(len(models)))
ax.set_xticklabels([m.replace("_", " ") for m in models], fontsize=10)
ax.set_yticks(range(len(prompts)))
ax.set_yticklabels(prompts, fontsize=10)

for i in range(len(prompts)):
    for j in range(len(models)):
        v = acc_matrix[i, j]
        txt = f"{v:.2f}"
        # Use white text on dark cells, black on light
        lum = 0.299*v + 0.587*(1-v) + 0.114*(1-v)  # rough luminance proxy
        txt_color = "white" if v < 0.72 else "black"
        ax.text(j, i, txt, ha="center", va="center", color=txt_color,
                fontsize=10, fontweight="bold")

ax.set_title("Accuracy Heatmap: Model x Prompt\n(scored cells)", pad=12)
cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.06)
cbar.set_label("Accuracy", fontsize=9.5)
cbar.ax.tick_params(labelsize=8.5)
ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
ax.set_xticks(np.arange(-0.5, len(models), 1), minor=True)
ax.set_yticks(np.arange(-0.5, len(prompts), 1), minor=True)
ax.grid(which="minor", color="white", linestyle="-", linewidth=1.5)
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "chart_2_heatmap_accuracy.png"), bbox_inches="tight", facecolor="white")
plt.close()

# ============================================================
# CHART 3: Donut - outcome distribution
# ============================================================
counts = {"CORRECT": 0, "INCORRECT": 0, "UNSCORABLE": 0}
for r in rows:
    counts[r["outcome"]] += 1
labels = [f"{k}\n{v} ({v/200*100:.0f}%)" for k, v in counts.items()]
sizes = [counts[k] for k in counts]
colors_pie = [COLOR_CORRECT, COLOR_INCORRECT, COLOR_UNSCORABLE]

fig, ax = plt.subplots(figsize=(5.6, 4.4))
wedges, texts = ax.pie(sizes, colors=colors_pie, startangle=90, counterclock=False,
                       wedgeprops=dict(width=0.4, edgecolor="white", linewidth=2))

# Add percentage labels inside each wedge
for i, w in enumerate(wedges):
    ang = (w.theta2 - w.theta1) / 2.0 + w.theta1
    y = np.sin(np.deg2rad(ang)); x = np.cos(np.deg2rad(ang))
    pct = sizes[i] / sum(sizes) * 100
    ax.text(0.62*x, 0.62*y, f"{pct:.0f}%", ha="center", va="center",
            fontsize=11, fontweight="bold", color="white")

# Legend outside
ax.legend(wedges, [f"{k}: {v}" for k, v in counts.items()],
          loc="center left", bbox_to_anchor=(1.02, 0.5),
          fontsize=9.5, frameon=False)
ax.set_title("Evaluation Outcome Distribution\n(200 cells)", pad=14)
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "chart_3_donut_outcome_distribution.png"), bbox_inches="tight", facecolor="white")
plt.close()

# ============================================================
# CHART 4: Stacked bar - outcomes per prompt, grouped by model
# ============================================================
fig, ax = plt.subplots(figsize=(10, 4.2))
x = np.arange(len(prompts))
width = 0.38

for j, m in enumerate(models):
    offset = (j - 0.5) * width
    bottoms = np.zeros(len(prompts))
    for i, p in enumerate(prompts):
        c, ic, u = get_counts(p, m)
        # CORRECT segment
        ax.bar(x[i] + offset, c, width, bottom=bottoms[i],
               color=COLOR_CORRECT, edgecolor="white", linewidth=0.4, zorder=3)
        bottoms[i] += c
        # INCORRECT segment
        ax.bar(x[i] + offset, ic, width, bottom=bottoms[i],
               color=COLOR_INCORRECT, edgecolor="white", linewidth=0.4, zorder=3)
        bottoms[i] += ic
        # UNSCORABLE segment
        ax.bar(x[i] + offset, u, width, bottom=bottoms[i],
               color=COLOR_UNSCORABLE, edgecolor="white", linewidth=0.4, zorder=3)

ax.set_xticks(x); ax.set_xticklabels(prompts, fontsize=10)
ax.set_ylabel("Cell count (n=20 per model-prompt)", fontsize=10.5)
ax.set_ylim(0, 22)
ax.set_title("Outcome Stack: CORRECT / INCORRECT / UNSCORABLE by Prompt and Model", pad=14)
legend_elems = [Patch(facecolor=COLOR_CORRECT, label="CORRECT"),
                Patch(facecolor=COLOR_INCORRECT, label="INCORRECT"),
                Patch(facecolor=COLOR_UNSCORABLE, label="UNSCORABLE")]
ax.legend(handles=legend_elems, loc="upper right", fontsize=9.5, frameon=False, ncol=3)
ax.grid(axis="y", alpha=0.25, linestyle="--", zorder=0)
ax.spines[["top", "right"]].set_visible(False)
ax.set_axisbelow(True)
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "chart_4_stacked_bar_outcomes.png"), bbox_inches="tight", facecolor="white")
plt.close()

# ============================================================
# CHART 5: Funnel - 200 -> scorable -> correct -> incorrect
# ============================================================
total = len(rows)
scorable = sum(1 for r in rows if r["scorable"] == "Yes")
correct = sum(1 for r in rows if r["correct"] == "Yes")
incorrect = sum(1 for r in rows if r["wrong"] == "Yes")
unscorable = total - scorable

stages = ["Total cells", "Scorable cells", "CORRECT", "INCORRECT", "UNSCORABLE"]
values = [total, scorable, correct, incorrect, unscorable]
stage_colors = [COLOR_MODEL1, COLOR_CORRECT, COLOR_CORRECT, COLOR_INCORRECT, COLOR_UNSCORABLE]

fig, ax = plt.subplots(figsize=(7.5, 4.0))
# Horizontal bars centered
y = np.arange(len(stages))[::-1]
max_w = 1.0
for i, (v, stage) in enumerate(zip(values, stages)):
    w = v / total
    left = (1 - w) / 2
    ax.barh(y[i], w, height=0.5, left=left, color=stage_colors[i],
            edgecolor="white", linewidth=1.5, zorder=3)
    ax.text(0.5, y[i], f"{v}\n({v/total*100:.0f}%)", ha="center", va="center",
            fontsize=10.5, fontweight="bold", color="white", zorder=4)
    ax.text(-0.06, y[i], stage, ha="right", va="center", fontsize=10)

ax.set_yticks([])
ax.set_xticks([])
ax.set_xlim(0, 1)
ax.set_title("Evaluation Funnel: 200 GSM8K Cells", pad=14)
for spine in ax.spines.values():
    spine.set_visible(False)
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "chart_5_funnel_evaluation.png"), bbox_inches="tight", facecolor="white")
plt.close()

print("Generated 5 clean charts in:", OUT_DIR)
for fn in sorted(os.listdir(OUT_DIR)):
    print("  ", fn)
