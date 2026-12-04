"""The radar slate's stage programs: research -> draft -> publish.

Sessions per brief, when nothing needs repair: research 1, draft 1 author + 2 reader
judges, publish 0. The structural checks, the publish and the commit are deterministic.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from ..engine.checks import CheckResult
from ..engine.judges import Judge, run_stale_judges
from ..engine.stage import StageContext, StageOutcome, StageProgram, reports
from ..prompts import build_repair_prompt
from .config import radar_memory_path
from .prompts import (
    build_radar_draft_prompt,
    build_radar_research_prompt,
    build_radar_revise_prompt,
)

STEER_ENV = "RADAR_STEER"   # optional one-run editorial nudge for the research session
CANDIDATES_FILENAME = "radar-candidates.json"
MIN_SOURCES = 2
MAX_RESEARCH_REPAIRS = 1
PUBLISH_COMMIT_PATHS = ("src/content/radar", "pipeline/memory")
LANGS = ("fr", "en")


def published_briefs_summary(repo_root: Path) -> str:
    """The research AVOID list (advisory: an unreadable store yields an empty list)."""
    from ..memory.topic_memory import TopicMemory

    try:
        records = TopicMemory.load(radar_memory_path(repo_root)).records()
    except Exception:  # noqa: BLE001 -- advisory only, never gate the run on it
        return ""
    return "\n".join(f"- {r.title} :: {r.dedup_key}" for r in records if r.dedup_key)


def candidates_problems(path: Path) -> list[str]:
    """What stops the draft from using the research output (empty == usable)."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"{path.name}: {exc}"]
    candidates = data.get("candidates") if isinstance(data, dict) else data
    if not isinstance(candidates, list) or not candidates or not isinstance(candidates[0], dict):
        return [f"{path.name}: expected a ranked list of candidates, best first"]
    sources = candidates[0].get("sources")
    usable = [
        source
        for source in sources or []
        if isinstance(source, dict)
        and str(source.get("url", "")).strip()
        and str(source.get("excerpt", "")).strip()
    ]
    if len(usable) < MIN_SOURCES:
        return [
            f"{path.name}: the top candidate needs >= {MIN_SOURCES} sources, each with a "
            f"url and a verbatim excerpt (found {len(usable)})"
        ]
    return []


def research(ctx: StageContext) -> StageOutcome:
    candidates = ctx.task_dir() / CANDIDATES_FILENAME
    prompt = build_radar_research_prompt(
        repo_root=ctx.repo_root,
        run_dir=ctx.run_dir,
        topic_memory_summary=published_briefs_summary(ctx.repo_root),
        editorial_steer=os.environ.get(STEER_ENV, ""),
    )
    ctx.session("author", prompt)
    problems = candidates_problems(candidates)
    for attempt in range(1, MAX_RESEARCH_REPAIRS + 1):
        if not problems:
            break
        ctx.session(
            f"repair-{attempt}",
            build_repair_prompt(original_prompt=prompt, check_report="\n".join(problems)),
        )
        problems = candidates_problems(candidates)
    return StageOutcome.done() if not problems else StageOutcome.blocked("\n".join(problems))


def _stage_args(ctx: StageContext) -> tuple[str, ...]:
    return ("--run-dir", str(ctx.run_dir), "--repo-root", str(ctx.repo_root))


def write_reader_texts(ctx: StageContext) -> dict[str, Path]:
    """One file per language holding the brief as a reader meets it: title, summary, body."""
    from .stages import DRAFT_REL, ENTRY_FILENAME, RadarEntry

    entry = RadarEntry.from_dict(
        json.loads((ctx.run_dir / DRAFT_REL / ENTRY_FILENAME).read_text(encoding="utf-8"))
    )
    paths: dict[str, Path] = {}
    for lang in LANGS:
        fields = entry.fields(lang)
        path = ctx.task_dir() / f"reader-{lang}.md"
        path.write_text(
            f"# {fields['title']}\n\n{fields['summary']}\n\n{fields['body']}\n", encoding="utf-8"
        )
        paths[lang] = path
    return paths


def reader_judges(ctx: StageContext, texts: dict[str, Path]) -> list[Judge]:
    from ..voice.judge import build_reader_judge_prompt

    return [
        Judge(
            name=f"reader-{lang}",
            prompt=build_reader_judge_prompt(
                repo_root=ctx.repo_root,
                text_path=texts[lang],
                out_path=ctx.task_dir() / f"style-{lang}.json",
                lang=lang,
            ),
            inputs=(texts[lang],),
            outputs=(ctx.task_dir() / f"style-{lang}.json",),
        )
        for lang in LANGS
    ]


def _draft_failures(ctx: StageContext) -> list[CheckResult]:
    """Structure and voice rules first; the reader judges only read a brief that passes."""
    from .stages import reader_judge_problems

    check = ctx.module("check", "pipeline.radar.stages", "check", *_stage_args(ctx))
    if not check.ok:
        return [check]
    run_stale_judges(ctx, reader_judges(ctx, write_reader_texts(ctx)))
    problems = reader_judge_problems(ctx.run_dir)
    return [CheckResult("reader-judges", False, "\n".join(problems))] if problems else []


def draft(ctx: StageContext) -> StageOutcome:
    ctx.session(
        "author", build_radar_draft_prompt(repo_root=ctx.repo_root, run_dir=ctx.run_dir)
    )
    failed = _draft_failures(ctx)
    for round_number in range(1, ctx.config.max_revise_rounds + 1):
        if not failed:
            break
        ctx.session(
            f"revise-{round_number}",
            build_radar_revise_prompt(
                repo_root=ctx.repo_root, run_dir=ctx.run_dir, problems=reports(failed)
            ),
        )
        failed = _draft_failures(ctx)
    return StageOutcome.done() if not failed else StageOutcome.blocked(reports(failed))


def publish(ctx: StageContext) -> StageOutcome:
    published = ctx.module("publish", "pipeline.radar.stages", "publish", *_stage_args(ctx))
    return StageOutcome.done() if published.ok else StageOutcome.blocked(published.report())


PROGRAMS: dict[str, StageProgram] = {"research": research, "draft": draft, "publish": publish}
COMMIT_PATHS: dict[str, tuple[str, ...]] = {"publish": PUBLISH_COMMIT_PATHS}

__all__ = [
    "PROGRAMS",
    "COMMIT_PATHS",
    "research",
    "draft",
    "publish",
    "candidates_problems",
    "write_reader_texts",
    "reader_judges",
    "published_briefs_summary",
]
