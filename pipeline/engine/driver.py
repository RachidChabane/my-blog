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


def commit_paths(repo_root: Path, paths: tuple[str, ...], message: str) -> bool:
    """Commit what changed under ``paths`` (and nothing else). True when a commit was made."""
    existing = [path for path in paths if (repo_root / path).exists()]
    if not existing:
        return False
    subprocess.run(["git", "add", "--", *existing], cwd=str(repo_root), check=True)
    staged = subprocess.run(
        ["git", "diff", "--cached", "--quiet", "--", *existing], cwd=str(repo_root)
    )
    if staged.returncode == 0:
        return False
    subprocess.run(
        ["git", "commit", "-m", message, "--", *existing], cwd=str(repo_root), check=True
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
        ctx = StageContext(
            config=self.config,
            run_dir=slate.run_dir,
            task_id=task_id,
            sessions=self.sessions,
            gate_names=list(task.get("gates_extra") or []),
        )
        outcome = self.programs[task_id](ctx)
        if not outcome.ok:
            print(f"  {task_id} BLOCKED\n{outcome.reason}", flush=True)
            state.set_status(task_id, STATUS_BLOCKED, block_reason=outcome.reason)
            return outcome
        paths = self.commit.get(task_id)
        if paths:
            commit_paths(self.config.repo_root, paths, str(task["commit_message"]))
        state.set_status(task_id, STATUS_DONE)
        print(f"  {task_id} done", flush=True)
        return outcome


__all__ = ["DirectDriver", "commit_paths"]
