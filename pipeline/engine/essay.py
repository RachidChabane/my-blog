"""The essay slate's stage programs: research -> select -> argue -> draft -> publish.

Each program asks for a session only where a model has to decide something, and runs the
deterministic part itself. Sessions per article, when nothing needs repair: research 1,
select 1, argue 2 judges, draft 1 author + 4 judges, publish 1.

``pipeline.stages.*`` and ``pipeline.gate.*`` are imported inside the functions: this
module is reachable from the scheduler entry point, and those packages hold ``-m`` CLIs.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from ..config import PipelineConfig
from ..prompts import (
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
from .checks import CheckResult
from .judges import Judge, run_stale_judges
from .stage import StageContext, StageOutcome, StageProgram, reports

LESSON_TOPIC_PREFIX = "lesson-"
MAX_ARTIFACT_REPAIRS = 1
PUBLISH_COMMIT_PATHS = ("src/content", "pipeline/memory")
LANGS = ("fr", "en")


def topic_memory_path(config: PipelineConfig) -> Path:
    return config.repo_root / "pipeline" / "memory" / "topic_memory.json"


def published_topics_summary(config: PipelineConfig) -> str:
    """The research AVOID list. Advisory: an unreadable store yields an empty list (the
    select stage's dedup reads the same file and fails loudly on real corruption)."""
    from ..memory.topic_memory import TopicMemory

    try:
        records = TopicMemory.load(topic_memory_path(config)).records()
    except Exception:  # noqa: BLE001 -- advisory only, never gate the run on it
        return ""
    return "\n".join(f"- {r.title} :: {r.dedup_key}" for r in records if r.dedup_key)


def write_until_valid(ctx: StageContext, prompt: str, check) -> CheckResult:
    """One author session, then at most ``MAX_ARTIFACT_REPAIRS`` repair sessions while the
    deterministic ``check`` rejects the artifact. Returns the last check result."""
    ctx.session("author", prompt)
    result = check()
    for attempt in range(1, MAX_ARTIFACT_REPAIRS + 1):
        if result.ok:
            break
        ctx.session(
            f"repair-{attempt}",
            build_repair_prompt(original_prompt=prompt, check_report=result.report()),
        )
        result = check()
    return result


# --------------------------------------------------------------------------- research


def research(ctx: StageContext) -> StageOutcome:
    candidates = ctx.task_dir() / "candidates.json"
    prompt = build_research_prompt(
        repo_root=ctx.repo_root,
        run_dir=ctx.run_dir,
        topic_memory_summary=published_topics_summary(ctx.config),
    )
    result = write_until_valid(
        ctx,
        prompt,
        lambda: ctx.module(
            "candidates", "pipeline.stages.research", "--validate", str(candidates)
        ),
    )
    return StageOutcome.done() if result.ok else StageOutcome.blocked(result.report())


# --------------------------------------------------------------------------- select


def select(ctx: StageContext) -> StageOutcome:
    brief = ctx.task_dir() / "brief.md"
    dedup = ctx.module(
        "dedup",
        "pipeline.stages.select",
        "dedup",
        "--run-dir",
        str(ctx.run_dir),
        "--memory",
        str(topic_memory_path(ctx.config)),
    )
    if not dedup.ok:
        return StageOutcome.blocked(dedup.report())
    prompt = build_select_prompt(
        repo_root=ctx.repo_root, run_dir=ctx.run_dir, dedup_report=dedup.output
    )
    result = write_until_valid(
        ctx,
        prompt,
        lambda: ctx.module("brief", "pipeline.stages.select", "validate-brief", str(brief)),
    )
    return StageOutcome.done() if result.ok else StageOutcome.blocked(result.report())


# --------------------------------------------------------------------------- argue


def _write_json(path: Path, payload: object) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def write_argue_payloads(ctx: StageContext) -> tuple[Path, Path]:
    """The two judges' inputs: the thesis alone, and the chosen candidate's sources alone."""
    from ..stages.research import CandidatesDoc
    from ..stages.select import parse_brief

    brief = parse_brief((ctx.task_dir("select") / "brief.md").read_text(encoding="utf-8"))
    topic_id = brief.chosen_topic_id or ""
    thesis = _write_json(
        ctx.task_dir() / "thesis.json",
        {
            "angle": brief.angle,
            "claim_skeleton": brief.claim_skeleton,
            "lesson": topic_id.startswith(LESSON_TOPIC_PREFIX),
        },
    )
    doc = CandidatesDoc.load_path(ctx.task_dir("research") / "candidates.json")
    chosen = next((c for c in doc.candidates if c.topic_id == topic_id), None)
    sources = _write_json(
        ctx.task_dir() / "sources.json",
        [
            {
                "label": s.label,
                "url": s.url,
                "source_date": s.source_date,
                "excerpt": s.excerpt,
            }
            for s in (chosen.sources if chosen else [])
        ],
    )
    return thesis, sources


def argue(ctx: StageContext) -> StageOutcome:
    thesis, sources = write_argue_payloads(ctx)
    argument = ctx.task_dir() / "argument.json"
    independence = ctx.task_dir() / "independence.json"
    judges = [
        Judge(
            name="argument",
            prompt=build_argument_judge_prompt(thesis_path=thesis, out_path=argument),
            inputs=(thesis,),
            outputs=(argument,),
        ),
        Judge(
            name="independence",
            prompt=build_independence_judge_prompt(
                sources_path=sources, out_path=independence
            ),
            inputs=(sources,),
            outputs=(independence,),
        ),
    ]
    run_stale_judges(ctx, judges)
    failed = ctx.failed_gates()
    return StageOutcome.done() if not failed else StageOutcome.blocked(reports(failed))


# --------------------------------------------------------------------------- draft


def write_evidence_payload(ctx: StageContext) -> Path | None:
    """The evidence judge's input, built from the claim->source map: sources with their
    excerpts and, per language, the claims with the source each cites. ``None`` when the
    map cannot be read (the structural checks report why)."""
    from ..contracts.claim_source_map import ClaimSourceMap, ContractError

    try:
        csm = ClaimSourceMap.load_path(ctx.task_dir() / "claim_source_map.json")
    except (ContractError, OSError, ValueError):
        return None
    payload = {
        "sources": [
            {
                "source_id": s.source_id,
                "label": s.label,
                "url": s.url,
                "source_date": s.source_date,
                "excerpt": s.excerpt,
            }
            for s in csm.sources
        ],
        "claims": {
            lang: [
                {
                    "claim": c.claim,
                    "source_id": c.source_id,
                    **({"excerpt_span": c.excerpt_span.to_dict()} if c.excerpt_span else {}),
                }
                for c in csm.claims_for(lang)
            ]
            for lang in LANGS
        },
    }
    return _write_json(ctx.task_dir() / "evidence.json", payload)


def draft_judges(ctx: StageContext, evidence: Path) -> list[Judge]:
    from ..voice.judge import build_reader_judge_prompt

    d = ctx.task_dir()
    brief = ctx.task_dir("select") / "brief.md"
    judges = [
        Judge(
            name="evidence",
            prompt=build_evidence_judge_prompt(run_dir=ctx.run_dir, evidence_path=evidence),
            inputs=(evidence,),
            outputs=(d / "factcheck-fr.json", d / "factcheck-en.json", d / "source_quality.json"),
        ),
        Judge(
            name="editorial",
            prompt=build_editorial_judge_prompt(run_dir=ctx.run_dir),
            inputs=(brief, d / "draft-en.md"),
            outputs=(d / "editorial.json",),
        ),
    ]
    for lang in LANGS:
        judges.append(
            Judge(
                name=f"reader-{lang}",
                prompt=build_reader_judge_prompt(
                    repo_root=ctx.repo_root,
                    text_path=d / f"draft-{lang}.md",
                    out_path=d / f"style-{lang}.json",
                    lang=lang,
                ),
                inputs=(d / f"draft-{lang}.md",),
                outputs=(d / f"style-{lang}.json",),
            )
        )
    return judges


def _structural_failures(ctx: StageContext) -> list[CheckResult]:
    run_dir = str(ctx.run_dir)
    results = [
        ctx.module("draft-validate", "pipeline.stages.draft", "validate", "--run-dir", run_dir),
        ctx.module("review-check", "pipeline.stages.review", "check", "--run-dir", run_dir),
    ]
    return [result for result in results if not result.ok]


def _draft_failures(ctx: StageContext) -> list[CheckResult]:
    """Structure first; the judges and the gates only run on a structurally valid draft."""
    structural = _structural_failures(ctx)
    if structural:
        return structural
    evidence = write_evidence_payload(ctx)
    if evidence is None:
        return [CheckResult("evidence", False, "claim_source_map.json is unreadable")]
    run_stale_judges(ctx, draft_judges(ctx, evidence))
    return ctx.failed_gates()


def draft(ctx: StageContext) -> StageOutcome:
    ctx.session("author", build_draft_prompt(repo_root=ctx.repo_root, run_dir=ctx.run_dir))
    failed = _draft_failures(ctx)
    for round_number in range(1, ctx.config.max_revise_rounds + 1):
        if not failed:
            break
        ctx.session(
            f"revise-{round_number}",
            build_revise_prompt(
                repo_root=ctx.repo_root, run_dir=ctx.run_dir, gate_reports=reports(failed)
            ),
        )
        failed = _draft_failures(ctx)
    return StageOutcome.done() if not failed else StageOutcome.blocked(reports(failed))


# --------------------------------------------------------------------------- publish


def _restore_concept_store(repo_root: Path) -> None:
    """Put the concept store back as committed."""
    from ..stages.concepts import CONCEPTS_REL

    subprocess.run(
        ["git", "checkout", "--", CONCEPTS_REL],
        cwd=str(repo_root),
        check=False,
        capture_output=True,
    )


def publish(ctx: StageContext) -> StageOutcome:
    run_dir, repo_root = str(ctx.run_dir), str(ctx.repo_root)
    published = ctx.module(
        "publish", "pipeline.stages.publish", "publish",
        "--run-dir", run_dir, "--repo-root", repo_root,
    )
    if not published.ok:
        return StageOutcome.blocked(published.report())
    manifest = json.loads((ctx.task_dir() / "published.json").read_text(encoding="utf-8"))
    article_en = next(a for a in manifest["articles"] if a["lang"] == "en")
    prompt = build_concepts_prompt(
        repo_root=ctx.repo_root,
        run_dir=ctx.run_dir,
        translation_key=manifest["translationKey"],
        article_path=ctx.repo_root / article_en["path"],
    )
    concepts = write_until_valid(
        ctx,
        prompt,
        lambda: ctx.module(
            "concepts", "pipeline.stages.concepts", "validate", "--repo-root", repo_root
        ),
    )
    if not concepts.ok:
        # The article is published and sound; an invalid concept store would break the
        # site build, so the graph keeps yesterday's store and misses this one article.
        print(f"  concept store invalid after repair; restored\n{concepts.report()}", flush=True)
        _restore_concept_store(ctx.repo_root)
    return StageOutcome.done()


PROGRAMS: dict[str, StageProgram] = {
    "research": research,
    "select": select,
    "argue": argue,
    "draft": draft,
    "publish": publish,
}
COMMIT_PATHS: dict[str, tuple[str, ...]] = {"publish": PUBLISH_COMMIT_PATHS}

__all__ = [
    "PROGRAMS",
    "COMMIT_PATHS",
    "research",
    "select",
    "argue",
    "draft",
    "publish",
    "write_argue_payloads",
    "write_evidence_payload",
    "draft_judges",
    "published_topics_summary",
]
