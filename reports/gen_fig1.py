#!/usr/bin/env python3
"""Generate system block diagram (Fig. 1) for AIML-141 IEEE paper."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import os

OUT = r"D:\CAPSTONE\prompt_sensitivity\reports\charts\fig_1_block_diagram.png"
os.makedirs(os.path.dirname(OUT), exist_ok=True)

fig, ax = plt.subplots(figsize=(7.2, 3.4))
ax.set_xlim(0, 10)
ax.set_ylim(0, 7)
ax.axis("off")

# Box style
box_style = dict(boxstyle="round,pad=0.4", facecolor="#f5f5f5", edgecolor="#333333", linewidth=1.2)

# Row 1: Input stage
ax.add_patch(FancyBboxPatch((0.3, 4.6), 3.0, 1.6, **box_style))
ax.text(1.8, 5.4, "GSM8K Test Sampling\n(n = 20, seed = 42)", ha="center", va="center", fontsize=8.5, fontweight="bold")
ax.add_patch(FancyBboxPatch((3.7, 4.6), 3.0, 1.6, **box_style))
ax.text(5.2, 5.4, "Versioned Prompts\nP0\u2013P4 (v1)", ha="center", va="center", fontsize=8.5, fontweight="bold")
ax.add_patch(FancyBboxPatch((7.1, 4.6), 2.6, 1.6, **box_style))
ax.text(8.4, 5.4, "Frozen Decoding\ntemp=0, top_p=1,\nmax_tokens=256", ha="center", va="center", fontsize=8, fontweight="bold")

# Row 2: Model invocation
ax.add_patch(FancyBboxPatch((0.3, 2.6), 4.4, 1.4, **box_style))
ax.text(2.5, 3.3, "Unified Groq / Ollama Adapter", ha="center", va="center", fontsize=8.5, fontweight="bold")
ax.add_patch(FancyBboxPatch((5.1, 2.6), 4.6, 1.4, **box_style))
ax.text(7.4, 3.3, "groq_gpt_oss_20b  /  ollama_gemma3_4b", ha="center", va="center", fontsize=8.5, fontweight="bold")

# Row 3: Raw log
ax.add_patch(FancyBboxPatch((2.3, 0.6), 2.8, 1.4, **box_style))
ax.text(3.7, 1.3, "Immutable Raw Log\n(results.jsonl)", ha="center", va="center", fontsize=8.5, fontweight="bold")

# Row 4: Scoring + Analysis
ax.add_patch(FancyBboxPatch((0.3, 0.6), 1.6, 1.4, **box_style))
ax.text(1.1, 1.3, "Decoupled\nExtraction &\nScoring", ha="center", va="center", fontsize=8, fontweight="bold")
ax.add_patch(FancyBboxPatch((5.5, 0.6), 4.2, 1.4, **box_style))
ax.text(7.6, 1.3, "Statistical Prompt-Sensitivity\n&\nRanking Reversal Analysis", ha="center", va="center", fontsize=8, fontweight="bold")

# Arrows
def arrow(x1, y1, x2, y2, style="-|>", lw=1.4, color="#444444"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=12,
                                 linewidth=lw, color=color, shrinkA=4, shrinkB=4))

arrow(3.35, 5.4, 3.7, 5.4)   # sampling -> prompts
arrow(6.75, 5.4, 7.1, 5.4)   # prompts -> decoding
arrow(1.8, 4.6, 1.8, 4.0)    # down to adapter
arrow(6.7, 4.6, 6.7, 4.0)    # down to adapter
arrow(2.5, 3.95, 2.5, 2.6)   # adapter row down (left side)
arrow(6.0, 2.6, 6.0, 4.0)    # from decoding down to adapter (actually adapter spans)
arrow(3.7, 2.6, 3.7, 1.4)    # adapter down to raw log
arrow(2.3, 2.0, 2.3, 0.6+1.4) # actually adapter->raw log
arrow(1.1, 0.6, 2.3, 1.3)    # extraction <- raw log
arrow(3.7, 0.6, 5.5, 1.3)    # raw log -> analysis

ax.text(0.3, 6.6, "AIML-141 Evaluation Pipeline", fontsize=10, fontweight="bold", ha="left")
ax.text(0.3, 6.25, "Fig. 1. System block diagram of the AIML-141 prompt-sensitivity evaluation workflow.", fontsize=7.5, style="italic", ha="left", color="#444444")

plt.tight_layout()
plt.savefig(OUT, dpi=300, bbox_inches="tight", facecolor="white")
plt.close()
print("Block diagram saved to", OUT)