"""Fresh judges: one session per judgment, re-run only when what it read has changed.

Judge != author is structural here: a judge is a new session that receives its own prompt
and nothing of the author's context. A judge writes its findings file itself; the gate
that reads that file decides, and nobody edits a verdict.

Freshness is by content. ``judged.json`` in the stage directory records, per judge, the
hash of the inputs it read. After a revision only the judges whose inputs moved run again.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from .stage import StageContext

JUDGED_LEDGER_NAME = "judged.json"
MISSING_INPUT_DIGEST = "missing"
JUDGE_ATTEMPTS = 2


@dataclass(frozen=True)
class Judge:
    name: str                     # session step label and ledger key
    prompt: str
    inputs: tuple[Path, ...]      # files whose content the verdict depends on
    outputs: tuple[Path, ...]     # findings files the judge writes


def inputs_digest(inputs: tuple[Path, ...]) -> str:
    digest = hashlib.sha256()
    for path in inputs:
        try:
            digest.update(path.read_bytes())
        except OSError:
            digest.update(MISSING_INPUT_DIGEST.encode())
        digest.update(b"\0")
    return digest.hexdigest()


def _read_ledger(path: Path) -> dict[str, str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _is_findings_file(path: Path) -> bool:
    """A findings file a gate can read: a JSON object (the gates check the rest)."""
    try:
        return isinstance(json.loads(path.read_text(encoding="utf-8")), dict)
    except (OSError, ValueError):
        return False


def is_stale(judge: Judge, ledger: dict[str, str]) -> bool:
    """A judge must run when its inputs changed or a findings file is absent or unreadable."""
    if not all(_is_findings_file(output) for output in judge.outputs):
        return True
    return ledger.get(judge.name) != inputs_digest(judge.inputs)


def run_stale_judges(ctx: StageContext, judges: list[Judge]) -> list[str]:
    """Run every stale judge in a fresh session; return the names that ran.

    A judge that leaves no readable findings file gets ``JUDGE_ATTEMPTS`` sessions in
    all; after that its gate fails closed on the missing file.
    """
    ledger_path = ctx.task_dir() / JUDGED_LEDGER_NAME
    ledger = _read_ledger(ledger_path)
    ran: list[str] = []
    for judge in judges:
        if not is_stale(judge, ledger):
            continue
        digest = inputs_digest(judge.inputs)
        for attempt in range(1, JUDGE_ATTEMPTS + 1):
            for output in judge.outputs:  # a stale verdict must never outlive its inputs
                output.unlink(missing_ok=True)
            suffix = "" if attempt == 1 else f"-retry-{attempt - 1}"
            ctx.session(f"judge-{judge.name}{suffix}", judge.prompt)
            if all(_is_findings_file(output) for output in judge.outputs):
                break
        ledger[judge.name] = digest
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        ledger_path.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")
        ran.append(judge.name)
    return ran


__all__ = ["Judge", "inputs_digest", "is_stale", "run_stale_judges", "JUDGED_LEDGER_NAME"]
