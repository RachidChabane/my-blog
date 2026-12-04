"""Editorial prompt builders: one pure function per session the engine starts.

``pipeline.engine.essay`` composes them into the stage programs. Every builder is
import-light (any ``pipeline.gate`` / ``pipeline.voice`` import is lazy, inside the
function), so ``import pipeline`` stays free of the stage and gate CLIs.
"""
from __future__ import annotations

from .argue import build_argument_judge_prompt, build_independence_judge_prompt
from .draft import (
    build_draft_prompt,
    build_editorial_judge_prompt,
    build_evidence_judge_prompt,
    build_revise_prompt,
)
from .publish import build_concepts_prompt
from .repair import build_repair_prompt
from .research import build_research_prompt
from .select import build_select_prompt

__all__ = [
    "build_research_prompt",
    "build_select_prompt",
    "build_argument_judge_prompt",
    "build_independence_judge_prompt",
    "build_draft_prompt",
    "build_evidence_judge_prompt",
    "build_editorial_judge_prompt",
    "build_revise_prompt",
    "build_concepts_prompt",
    "build_repair_prompt",
]
