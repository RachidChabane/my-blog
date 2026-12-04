"""The content-engine harness: assemble / drive / resume an editorial slate.

A run is a slate: ``pipeline/runs/<run_id>/tasks.yaml`` (the tasks, their order, their
gates) plus ``plans/`` (the state file and one ``task-<id>/`` directory of artifacts per
task). A ``SlateDriver`` drives it; production uses ``pipeline.engine.driver.DirectDriver``,
which runs one stage program per task. The state file is cpe's ``State``, read here for
resume and by the fallback policy, so cpe is imported lazily inside functions (after
``ensure_cpe_importable()``), never at module top: this module imports offline.
"""
from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import yaml

from .config import PipelineConfig, ensure_cpe_importable

# A blocked `argue` OR `draft` triggers the fallback-to-next-topic re-drive (section 7):
# both gate cadence and both re-run on a fallback (fallback.apply_fallback).
_FALLBACK_BLOCKING_TASKS = ("argue", "draft")


def _first_blocker(plan: ResumePlan) -> str | None:
    """The fallback-blocking task that is blocked (argue runs before draft, so at most
    one of the two is blocked at a time); None if neither is."""
    return next(
        (tid for tid in _FALLBACK_BLOCKING_TASKS if tid in plan.blocked), None
    )


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class AssembledSlate:
    """A materialized per-run slate (paths + topological task order)."""

    run_id: str
    run_dir: Path
    tasks_path: Path          # run_dir / "tasks.yaml"
    plans_dir: Path           # run_dir / "plans" (== defaults.plans_dir)
    slate_id: str             # == run_id (sticky, seeded into state.json)
    task_ids: list[str]       # topological order


@dataclass(frozen=True)
class SlateResult:
    """Outcome of one driver invocation."""

    exit_code: int
    complete: bool            # every task of the slate is done


@dataclass(frozen=True)
class ResumePlan:
    """Advisory read of cpe state — where a run stands."""

    done: list[str]
    in_flight: str | None     # first task in an in-progress cpe status
    next_task: str | None     # in_flight, else first eligible pending task
    blocked: list[str]
    complete: bool


@dataclass(frozen=True)
class RunResult:
    """The full result of a ``run(...)`` call."""

    run_id: str
    slate: AssembledSlate
    result: SlateResult
    plan: ResumePlan
    fallback_attempts: int = 0  # fallback-to-next-topic re-drives taken (OQ-14a)
    alerted: bool = False       # an ALERT.json was written (skip/dry or terminal block)


# ---------------------------------------------------------------------------
# Driver seam
# ---------------------------------------------------------------------------


class SlateDriver(Protocol):
    """Drives an assembled slate to completion (or interruption)."""

    def run_slate(self, slate: AssembledSlate, *, resume: bool) -> SlateResult:
        ...


# Claude Code project settings of a run dir. Every session of a run has cwd = the run
# dir, so this file is what makes a run session a bare worker: driven by its prompt, the
# house style and the gates only.
RUN_SETTINGS_RELPATH = Path(".claude") / "settings.json"
USER_SETTINGS_PATH = Path.home() / ".claude" / "settings.json"
USER_INSTRUCTIONS_PATH = Path.home() / ".claude" / "CLAUDE.md"
STANDARD_CONTEXT_ENV = "CLAUDE_CODE_DISABLE_1M_CONTEXT"


def _user_enabled_plugins(user_settings_path: Path) -> list[str]:
    """Plugins the owner enabled for their own sessions (none when unreadable)."""
    try:
        data = json.loads(user_settings_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    plugins = data.get("enabledPlugins") if isinstance(data, dict) else None
    if not isinstance(plugins, dict):
        return []
    return sorted(name for name, enabled in plugins.items() if enabled)


def run_settings(user_settings_path: Path = USER_SETTINGS_PATH) -> dict:
    """The settings of a run session.

    - no hooks: the owner's interactive hooks (a desktop notification each time a session
      stops) have no reader in an unattended run;
    - no auto memory, no personal instructions file, no personal plugins or connectors:
      none of it is about writing an article, and all of it is context every turn re-reads;
    - the standard context window: a session that outgrows it compacts instead of
      re-reading several hundred thousand tokens per turn.
    """
    return {
        "disableAllHooks": True,
        "autoMemoryEnabled": False,
        "claudeMdExcludes": [str(USER_INSTRUCTIONS_PATH)],
        "disableClaudeAiConnectors": True,
        "enabledPlugins": {name: False for name in _user_enabled_plugins(user_settings_path)},
        "env": {STANDARD_CONTEXT_ENV: "1"},
    }


def write_run_settings(run_dir: Path) -> Path:
    """Write the per-run Claude Code project settings."""
    path = run_dir / RUN_SETTINGS_RELPATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(run_settings(), indent=2) + "\n", encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# Validation + topo helpers
# ---------------------------------------------------------------------------


def validate_slate(raw: dict):
    """Validate via ``TasksFile.model_validate`` (raises on schema errors).

    NOT ``loader.load_tasks_file`` — that one ``sys.exit(1)``s and prints CLI
    warnings. The "zero warnings against the real loader" guarantee is proven
    separately by the test suite (running the written file through
    ``loader.load_tasks_file`` under captured stdout).
    """
    ensure_cpe_importable()
    from claude_plan_execute.schema import TasksFile

    return TasksFile.model_validate(raw)


def _topo_ids(tasks: list[dict]) -> list[str]:
    """Topological order of task ids via cpe ``deps.validate_dependencies``.

    Takes the TASK LIST (``raw["tasks"]``), not the file dict, and returns task
    dicts in order — projected to string ids. NOTE: cpe's
    ``validate_dependencies`` ``sys.exit(1)``s on a cycle or missing dep rather
    than raising; for the shipped (valid) template that path is never taken.
    """
    ensure_cpe_importable()
    from claude_plan_execute import deps

    ordered = deps.validate_dependencies(tasks)
    return [str(t["id"]) for t in ordered]


# ---------------------------------------------------------------------------
# Assemble / load / resume / run
# ---------------------------------------------------------------------------


def assemble_slate(
    run_id: str,
    config: PipelineConfig,
    *,
    overwrite: bool = False,
) -> AssembledSlate:
    """Materialize a per-run slate dir from the template (isolated run-dir).

    Copies the template, validates it, writes ``tasks.yaml`` deterministically, writes
    the run sessions' settings, and seeds ``plans/state.json`` with the ``slate_id``.
    """
    run_dir = config.runs_root / run_id
    tasks_path = run_dir / "tasks.yaml"
    plans_dir = run_dir / "plans"
    if tasks_path.exists() and not overwrite:
        raise FileExistsError(
            f"run {run_id!r} already assembled at {tasks_path}. Resume reloads "
            "(load_slate); pass overwrite=True to re-assemble."
        )
    plans_dir.mkdir(parents=True, exist_ok=True)

    raw = copy.deepcopy(
        yaml.safe_load(config.template_path.read_text(encoding="utf-8"))
    )
    validate_slate(raw)

    tasks_path.write_text(
        yaml.safe_dump(raw, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )

    task_ids = _topo_ids(raw["tasks"])
    write_run_settings(run_dir)

    ensure_cpe_importable()
    from claude_plan_execute.state import State

    state = State(plans_dir / "state.json")
    state.data["slate_id"] = run_id
    state.save()

    return AssembledSlate(
        run_id=run_id,
        run_dir=run_dir,
        tasks_path=tasks_path,
        plans_dir=plans_dir,
        slate_id=run_id,
        task_ids=task_ids,
    )


def load_slate(run_id: str, config: PipelineConfig) -> AssembledSlate:
    """Reload an already-assembled slate (the resume path). Never re-stamps."""
    run_dir = config.runs_root / run_id
    tasks_path = run_dir / "tasks.yaml"
    plans_dir = run_dir / "plans"
    if not tasks_path.exists():
        raise FileNotFoundError(
            f"run {run_id!r} not assembled (no {tasks_path}). Call "
            "assemble_slate(...) before resuming."
        )
    raw = yaml.safe_load(tasks_path.read_text(encoding="utf-8"))
    task_ids = _topo_ids(raw["tasks"])
    slate_id = run_id
    state_path = plans_dir / "state.json"
    if state_path.exists():
        ensure_cpe_importable()
        from claude_plan_execute.state import State

        slate_id = State(state_path).data.get("slate_id", run_id)
    return AssembledSlate(
        run_id=run_id,
        run_dir=run_dir,
        tasks_path=tasks_path,
        plans_dir=plans_dir,
        slate_id=slate_id,
        task_ids=task_ids,
    )


def resume_point(slate: AssembledSlate, config: PipelineConfig) -> ResumePlan:
    """Pure read of cpe state -> a resume report (advisory).

    ``in_flight`` is the first task in an in-progress status (derived from
    ``state.STATUSES``): a stage a crash interrupted. The report is advisory: the
    driver re-runs any task that is neither done nor blocked. No
    writes (reads ``state.data`` directly; does not auto-create entries).
    """
    ensure_cpe_importable()
    from claude_plan_execute.state import STATUSES, State

    in_progress = set(STATUSES) - {"pending", "done", "blocked", "split"}
    state = State(slate.plans_dir / "state.json")

    def status_of(tid: str) -> str:
        entry = state.data.get("tasks", {}).get(str(tid))
        return entry.get("status", "pending") if isinstance(entry, dict) else "pending"

    raw = yaml.safe_load(slate.tasks_path.read_text(encoding="utf-8"))
    deps_by_id = {
        str(t["id"]): [str(d) for d in t.get("depends_on", [])]
        for t in raw["tasks"]
    }

    statuses = {tid: status_of(tid) for tid in slate.task_ids}
    done = [tid for tid in slate.task_ids if statuses[tid] == "done"]
    blocked = [tid for tid in slate.task_ids if statuses[tid] == "blocked"]
    done_set = set(done)
    in_flight = next(
        (tid for tid in slate.task_ids if statuses[tid] in in_progress), None
    )
    next_pending = next(
        (
            tid
            for tid in slate.task_ids
            if statuses[tid] == "pending"
            and all(d in done_set for d in deps_by_id.get(tid, []))
        ),
        None,
    )
    next_task = in_flight if in_flight is not None else next_pending
    complete = all(statuses[tid] == "done" for tid in slate.task_ids)
    return ResumePlan(
        done=done,
        in_flight=in_flight,
        next_task=next_task,
        blocked=blocked,
        complete=complete,
    )


def run(
    run_id: str,
    config: PipelineConfig,
    driver: SlateDriver,
    *,
    resume: bool = False,
) -> RunResult:
    """Assemble (or reload, on resume) -> drive -> read the resume point, then run the
    fallback-to-next-topic re-drive loop (OQ-14a) if ``argue`` OR ``draft`` blocked.

    On a blocked ``argue`` or ``draft`` (the ``_FALLBACK_BLOCKING_TASKS``
    pair, section-7 cadence), ``fallback.apply_fallback`` rewrites the brief for the next
    fallback topic (or skips+alerts when the shortlist is dry / the budget is spent) and
    resets BOTH ``argue`` and ``draft`` to pending; we re-drive (resume) and re-read. After
    the budget is spent with the blocker still blocked, write a terminal ALERT.json naming
    it. A non-blocking block (e.g. ``research``) gives ``_first_blocker == None`` -> the
    loop is skipped (cron's generic-block alert handles it); existing resume/interrupt
    behavior is unchanged.
    """
    slate = (
        load_slate(run_id, config)
        if resume
        else assemble_slate(run_id, config)
    )
    result = driver.run_slate(slate, resume=resume)
    plan = resume_point(slate, config)

    from .gate import fallback as _fb  # LAZY — keep stages.* out of `import pipeline`

    attempts, alerted = 0, False
    blocker = _first_blocker(plan)
    while blocker is not None and attempts < config.fallback_topic_attempts:
        decision = _fb.apply_fallback(
            slate.run_dir, config, attempts_used=attempts, blocked_task=blocker
        )
        if decision.action == "skip":
            alerted = True  # apply_fallback already wrote ALERT.json (naming `blocker`)
            break
        attempts += 1
        result = driver.run_slate(slate, resume=True)
        plan = resume_point(slate, config)
        blocker = _first_blocker(plan)
    if blocker is not None and not alerted:
        _fb.write_alert(
            slate.run_dir,
            reason=f"terminal failure: {blocker} blocked after {attempts} fallback attempt(s)",
            blocked_task=blocker,
        )
        alerted = True
    return RunResult(
        run_id=run_id,
        slate=slate,
        result=result,
        plan=plan,
        fallback_attempts=attempts,
        alerted=alerted,
    )


__all__ = [
    "AssembledSlate",
    "SlateResult",
    "ResumePlan",
    "RunResult",
    "SlateDriver",
    "run_settings",
    "write_run_settings",
    "validate_slate",
    "assemble_slate",
    "load_slate",
    "resume_point",
    "run",
]
