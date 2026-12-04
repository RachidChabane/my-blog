"""``DirectDriver``: drive a slate by running each task's stage program in order.

The slate (``tasks.yaml``) names the tasks, their order, their gates and their commit
message; the state file (cpe's ``State``, so resume and the fallback policy read the same
shape) records where the run stands. A task whose program returns ``blocked`` stops the
slate: its dependents never run, which is what keeps publishing bilingual-or-nothing.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import yaml

from ..config import PipelineConfig, ensure_cpe_importable
from ..runner import AssembledSlate, SlateResult
from .session import SessionRunner, TmuxSessionRunner
from .stage import StageContext, StageOutcome, StageProgram

STATUS_DONE = "done"
STATUS_BLOCKED = "blocked"
STATUS_RUNNING = "implementing"   # cpe's in-progress status; resume reports it as in flight
EXIT_OK = 0
EXIT_INCOMPLETE = 1


def changed_files(repo_root: Path, paths: tuple[str, ...]) -> set[str]:
    """Repo-relative files under ``paths`` that differ from HEAD (modified or untracked)."""
    status = subprocess.run(
        ["git", "status", "--porcelain", "-z", "--untracked-files=all", "--", *paths],
        cwd=str(repo_root),
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return {entry[3:] for entry in status.split("\0") if entry}


def commit_files(repo_root: Path, files: set[str], message: str) -> bool:
    """Commit exactly ``files`` (and nothing else). True when a commit was made."""
    if not files:
        return False
    ordered = sorted(files)
    subprocess.run(["git", "add", "--", *ordered], cwd=str(repo_root), check=True)
    subprocess.run(
        ["git", "commit", "-m", message, "--", *ordered], cwd=str(repo_root), check=True
    )
    return True


class DirectDriver:
    """A ``SlateDriver`` that runs one stage program per task."""

    def __init__(
        self,
        config: PipelineConfig,
        programs: dict[str, StageProgram],
        *,
        commit: dict[str, tuple[str, ...]] | None = None,
        sessions: SessionRunner | None = None,
    ) -> None:
        self.config = config
        self.programs = programs
        self.commit = commit or {}
        self.sessions = sessions or TmuxSessionRunner(config)

    def run_slate(self, slate: AssembledSlate, *, resume: bool) -> SlateResult:
        ensure_cpe_importable()
        from claude_plan_execute.state import State

        state = State(slate.plans_dir / "state.json")
        tasks = {
            str(task["id"]): task
            for task in yaml.safe_load(slate.tasks_path.read_text(encoding="utf-8"))["tasks"]
        }
        for task_id in slate.task_ids:
            status = state.get(task_id).get("status")
            if status == STATUS_DONE:
                continue
            if status == STATUS_BLOCKED:
                return SlateResult(EXIT_INCOMPLETE, complete=False)
            outcome = self._run_task(slate, tasks[task_id], state)
            if not outcome.ok:
                return SlateResult(EXIT_INCOMPLETE, complete=False)
        return SlateResult(EXIT_OK, complete=True)

    def _run_task(self, slate: AssembledSlate, task: dict, state) -> StageOutcome:
        task_id = str(task["id"])
        print(f"--- {task_id} ---", flush=True)
        state.set_status(task_id, STATUS_RUNNING)
        try:
            outcome = self._run_program(slate, task)
        except Exception as exc:  # noqa: BLE001 -- a crash blocks the task, the run reports it
            outcome = StageOutcome.blocked(f"{type(exc).__name__}: {exc}")
        if not outcome.ok:
            print(f"  {task_id} BLOCKED\n{outcome.reason}", flush=True)
            state.set_status(task_id, STATUS_BLOCKED, block_reason=outcome.reason)
            return outcome
        state.set_status(task_id, STATUS_DONE)
        print(f"  {task_id} done", flush=True)
        return outcome

    def _run_program(self, slate: AssembledSlate, task: dict) -> StageOutcome:
        """Run the task's program, then commit the files it changed under its commit paths.

        Files already modified before the task ran belong to someone else and stay out of
        the commit.
        """
        task_id = str(task["id"])
        repo_root = self.config.repo_root
        paths = self.commit.get(task_id, ())
        before = changed_files(repo_root, paths) if paths else set()
        ctx = StageContext(
            config=self.config,
            run_dir=slate.run_dir,
            task_id=task_id,
            sessions=self.sessions,
            gate_names=list(task.get("gates_extra") or []),
        )
        outcome = self.programs[task_id](ctx)
        if outcome.ok and paths:
            mine = changed_files(repo_root, paths) - before
            commit_files(repo_root, mine, str(task["commit_message"]))
        return outcome


__all__ = ["DirectDriver", "changed_files", "commit_files"]
