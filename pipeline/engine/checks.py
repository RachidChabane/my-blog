"""Deterministic checks: the stage CLIs and the gates, run by the engine itself.

Every check is a subprocess on the interpreter that runs the pipeline, so a stage CLI
(``python -m pipeline.stages.select ...``) and a gate command from an invariants file
(``PYTHONPATH=../../.. python3 -m pipeline.gate.style ...``) see the same dependencies.
"""
from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

CHECK_TIMEOUT_SECONDS = 300
PATH_ENV = "PATH"
PYTHONPATH_ENV = "PYTHONPATH"


@dataclass(frozen=True)
class CheckResult:
    name: str
    ok: bool
    output: str

    def report(self) -> str:
        """The check's name and what it printed, for a repair prompt or a block reason."""
        return f"[{self.name}]\n{self.output.strip() or '(no output)'}"


@dataclass(frozen=True)
class Gate:
    """A named shell gate from an invariants file."""

    name: str
    command: str


def interpreter_first_path(path: str) -> str:
    """``path`` with this interpreter's directory first, so ``python3`` resolves to it."""
    own_dir = str(Path(sys.executable).parent)
    rest = [entry for entry in path.split(os.pathsep) if entry and entry != own_dir]
    return os.pathsep.join([own_dir, *rest])


def _env(repo_root: Path) -> dict[str, str]:
    return {
        **os.environ,
        PATH_ENV: interpreter_first_path(os.environ.get(PATH_ENV, "")),
        PYTHONPATH_ENV: str(repo_root),
    }


def _finish(name: str, proc: subprocess.CompletedProcess[str]) -> CheckResult:
    output = "\n".join(part for part in (proc.stdout, proc.stderr) if part.strip())
    return CheckResult(name=name, ok=proc.returncode == 0, output=output)


def run_module(repo_root: Path, cwd: Path, name: str, module: str, *args: str) -> CheckResult:
    """Run ``python -m <module> <args>`` with the repo importable."""
    try:
        proc = subprocess.run(
            [sys.executable, "-m", module, *args],
            cwd=str(cwd),
            env=_env(repo_root),
            capture_output=True,
            text=True,
            timeout=CHECK_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return CheckResult(name, False, f"timed out after {CHECK_TIMEOUT_SECONDS}s")
    return _finish(name, proc)


def run_gate(repo_root: Path, run_dir: Path, gate: Gate) -> CheckResult:
    """Run one invariants-file gate with cwd = the run dir (the gates' command contract)."""
    try:
        proc = subprocess.run(
            gate.command,
            shell=True,
            cwd=str(run_dir),
            env=_env(repo_root),
            capture_output=True,
            text=True,
            timeout=CHECK_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return CheckResult(gate.name, False, f"timed out after {CHECK_TIMEOUT_SECONDS}s")
    return _finish(gate.name, proc)


def load_gates(invariants_path: Path, names: list[str]) -> list[Gate]:
    """The gates called ``names`` from an invariants file, in the order asked.

    Raises ``KeyError`` on an unknown name: a slate that names a gate the invariants file
    does not define would otherwise run ungated.
    """
    entries = yaml.safe_load(Path(invariants_path).read_text(encoding="utf-8")) or []
    by_name = {str(entry["name"]): str(entry["command"]) for entry in entries}
    return [Gate(name=name, command=by_name[name]) for name in names]


__all__ = [
    "CheckResult",
    "Gate",
    "interpreter_first_path",
    "run_module",
    "run_gate",
    "load_gates",
]
