from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Callable


@dataclass(frozen=True)
class PromptVariant:
    id: str
    name: str
    version: str
    description: str
    template: str
    control_note: str

    def render(self, question: str) -> str:
        return self.template.format(question=question.strip())

    def to_dict(self) -> dict:
        return asdict(self)


# Controlled prompt set for AIML-141 sensitivity experiments.
# Task/question content is held constant; only framing/format instructions vary.
PROMPTS: list[PromptVariant] = [
    PromptVariant(
        id="P0_BASE",
        name="Base",
        version="v1",
        description="Direct task prompt with no additional framing.",
        template="Solve the following problem.\n\nProblem: {question}\n\nAnswer:",
        control_note="Baseline instruction; minimal guidance.",
    ),
    PromptVariant(
        id="P1_REPHRASE",
        name="Rephrase",
        version="v1",
        description="Semantically equivalent rephrased instruction.",
        template="Please work out the answer to this problem.\n\nProblem: {question}\n\nProvide your answer:",
        control_note="Paraphrased wording; same task and content.",
    ),
    PromptVariant(
        id="P2_STRUCTURED",
        name="Structured",
        version="v1",
        description="Explicit structured response guidance.",
        template=(
            "Solve the following problem carefully.\n\n"
            "Problem: {question}\n\n"
            "Respond in this structure:\n"
            "1. Given\n2. Steps\n3. Final answer"
        ),
        control_note="Adds response structure; no new task content.",
    ),
    PromptVariant(
        id="P3_COT_CUE",
        name="Chain-of-thought cue",
        version="v1",
        description="Requests step-by-step reasoning before final answer.",
        template=(
            "Solve the following problem. Think step by step before giving the final answer.\n\n"
            "Problem: {question}\n\n"
            "Reasoning and final answer:"
        ),
        control_note="Reasoning cue only; task/content unchanged.",
    ),
    PromptVariant(
        id="P4_OUTPUT_FORMAT",
        name="Output format constraint",
        version="v1",
        description="Constrains final answer format for easier extraction.",
        template=(
            "Solve the following problem.\n\n"
            "Problem: {question}\n\n"
            "Show your work briefly, then end with a line exactly in this form:\n"
            "Final answer: <answer>"
        ),
        control_note="Output-format constraint; task/content unchanged.",
    ),
]

PROMPT_BY_ID = {p.id: p for p in PROMPTS}


def list_prompts() -> list[dict]:
    return [p.to_dict() for p in PROMPTS]


def get_prompt(prompt_id: str) -> PromptVariant:
    if prompt_id not in PROMPT_BY_ID:
        raise KeyError(f"Unknown prompt_id: {prompt_id}")
    return PROMPT_BY_ID[prompt_id]


def render_prompt(prompt_id: str, question: str) -> str:
    return get_prompt(prompt_id).render(question)
