"""What a stage program is given and what it returns."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from ..config import PipelineConfig
from .checks import CheckResult, Gate, load_gates, run_gate, run_module
from .session import USAGE_LEDGER_NAME, SessionRequest, SessionResult, SessionRunner


@dataclass(frozen=True)
class StageOutcome:
    ok: bool
    reason: str = ""

    @classmethod
    def done(cls) -> StageOutcome:
        return cls(ok=True)

    @classmethod
    def blocked(cls, reason: str) -> StageOutcome:
        return cls(ok=False, reason=reason)


@dataclass(frozen=True)
class StageContext:
    """One stage's handle on the run: its directories, the model seam and the checks."""

    config: PipelineConfig
    run_dir: Path
    task_id: str
    sessions: SessionRunner
    gate_names: list[str] = field(default_factory=list)

    @property
    def repo_root(self) -> Path:
        return self.config.repo_root

    def task_dir(self, task_id: str | None = None) -> Path:
        return self.run_dir / "plans" / f"task-{task_id or self.task_id}"

    def session(self, step: str, prompt: str) -> SessionResult:
        """Run one fresh session for ``step`` and record its usage under this stage."""
        stage_dir = self.task_dir()
        stage_dir.mkdir(parents=True, exist_ok=True)
        return self.sessions.run(
            SessionRequest(
                label=f"{self.task_id}:{step}",
                prompt=prompt,
                cwd=self.run_dir,
                usage_path=stage_dir / USAGE_LEDGER_NAME,
            )
        )

    def module(self, name: str, module: str, *args: str) -> CheckResult:
        """Run a stage or gate CLI (``python -m <module>``) from the run dir."""
        return run_module(self.repo_root, self.run_dir, name, module, *args)

    def gates(self) -> list[Gate]:
        """This stage's gates, as the slate names them and the invariants file defines them."""
        if not self.gate_names:
            return []
        return load_gates(self.config.invariants_path, self.gate_names)

    def failed_gates(self) -> list[CheckResult]:
        results = [run_gate(self.repo_root, self.run_dir, gate) for gate in self.gates()]
        return [result for result in results if not result.ok]


StageProgram = Callable[[StageContext], StageOutcome]


def reports(results: list[CheckResult]) -> str:
    return "\n\n".join(result.report() for result in results)


__all__ = ["StageOutcome", "StageContext", "StageProgram", "reports"]
