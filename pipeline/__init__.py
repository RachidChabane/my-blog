"""my-blog content engine -- the autonomous editorial writing pipeline.

A run is a slate of dependent tasks (research -> select -> argue -> draft(FR+EN) ->
publish) driven by ``pipeline.engine``: one interactive Claude session (tmux, so it
bills to the subscription) per unit of judgment, and Python for everything else.

Public API is re-exported from ``pipeline.runner`` / ``pipeline.config`` /
``pipeline.fakes`` (see ``__all__`` below). ``pipeline.engine`` is imported from its
own modules: it reaches the stage and gate CLIs, which stay out of ``import pipeline``.
"""
from __future__ import annotations

from .config import (
    PipelineConfig,
    discover_cpe_home,
    ensure_cpe_importable,
)
from .contracts import (
    Claim,
    ClaimSourceMap,
    ContractError,
    Embedder,
    ExcerptSpan,
    PriorTopic,
    SourceRecord,
    TopicMemoryReader,
    cosine,
    load_topic_memory,
)
from .fakes import (
    FakeClaudeDriver,
    FakeEmbedder,
    FakeTopicMemory,
    tokenize,
)
from .prompts import (
    build_argument_judge_prompt,
    build_concepts_prompt,
    build_draft_prompt,
    build_editorial_judge_prompt,
    build_evidence_judge_prompt,
    build_independence_judge_prompt,
    build_repair_prompt,
    build_research_prompt,
    build_revise_prompt,
    build_select_prompt,
)
from .runner import (
    AssembledSlate,
    ResumePlan,
    RunResult,
    SlateDriver,
    SlateResult,
    assemble_slate,
    load_slate,
    resume_point,
    run,
)

__all__ = [
    "PipelineConfig",
    "discover_cpe_home",
    "ensure_cpe_importable",
    "SlateDriver",
    "FakeClaudeDriver",
    "AssembledSlate",
    "SlateResult",
    "ResumePlan",
    "RunResult",
    "assemble_slate",
    "load_slate",
    "resume_point",
    "run",
    # contracts (task 24)
    "Claim",
    "ClaimSourceMap",
    "ContractError",
    "ExcerptSpan",
    "SourceRecord",
    "Embedder",
    "PriorTopic",
    "TopicMemoryReader",
    "cosine",
    "load_topic_memory",
    # offline doubles (task 24)
    "FakeEmbedder",
    "FakeTopicMemory",
    "tokenize",
    # prompt builders, one per session the engine starts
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
# Stage symbols (DraftDoc / ReviewReport / StyleReport, ...) are intentionally NOT
# re-exported here: importing them would pull pipeline.stages.{draft,review,humanize}
# into sys.modules during `import pipeline`, reintroducing the runpy double-import
# RuntimeWarning the import-light stages package avoids (review-1.md I1). Import them
# directly from pipeline.stages.<name>, as the tests do.
#
# The M-4 gate package (task 26) is held to the SAME rule and is even stricter: NOTHING
# from pipeline.gate.* is re-exported here -- not the factcheck/grounding/style CLIs (same
# runpy hazard) and not pipeline.gate.fallback either. fallback imports pipeline.stages.
# {select,research}, so re-exporting it would pull those into `import pipeline` and break
# `python -m pipeline.stages.select`'s no-runpy guarantee. runner.run() imports fallback
# LAZILY; the tests import every gate symbol directly from pipeline.gate.<name>.
#
# Task 27 holds pipeline.stages.publish AND the whole pipeline.memory.* package to the same
# rule: only the import-light prompt builders are re-exported above. The publish
# stage CLI, pipeline.memory.topic_memory, and pipeline.memory.embedder are NOT re-exported
# (publish imports the other stages; that's safe under `python -m pipeline.stages.publish`
# only because none of them is the -m target, which requires they stay out of this eager
# graph). Import them directly from their submodules, as the tests do.
