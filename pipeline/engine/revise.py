"""The revise loop a draft stage runs after its author session.

While a check or a judge fails, a fresh revise session gets the failures and the checks
run again, up to ``max_revise_rounds`` times. A draft that passes may still carry notes
from its reader judges; one polish session works on them, and it can only improve the
draft: when the polished version fails anything, the version that passed is put back.
"""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from .checks import CheckResult
from .session import USAGE_LEDGER_NAME
from .stage import StageContext, StageOutcome, reports

Failures = Callable[[], list[CheckResult]]
RevisePrompt = Callable[[str], str]
POLISH_STEP = "polish"
READER_LANGS = ("fr", "en")
READER_NOTES_HEADER = (
    "The piece passes every gate. The reader judges still remarked on these passages; "
    "improve them and leave the rest as it is."
)


def reader_notes_report(stage_dir: Path) -> list[CheckResult]:
    """The reader judges' remarks on a draft they found clean, as one report (or none)."""
    from ..voice.judge import reader_notes

    lines = [
        line
        for lang in READER_LANGS
        for line in reader_notes(stage_dir / f"style-{lang}.json", lang)
    ]
    if not lines:
        return []
    return [CheckResult("reader-notes", False, "\n".join([READER_NOTES_HEADER, *lines]))]


def _snapshot(stage_dir: Path) -> dict[Path, bytes]:
    return {
        path: path.read_bytes()
        for path in stage_dir.iterdir()
        if path.is_file() and path.name != USAGE_LEDGER_NAME
    }


def _restore(stage_dir: Path, snapshot: dict[Path, bytes]) -> None:
    for path in stage_dir.iterdir():
        if path.is_file() and path.name != USAGE_LEDGER_NAME and path not in snapshot:
            path.unlink()
    for path, content in snapshot.items():
        path.write_bytes(content)


def revise_until_passing(
    ctx: StageContext, *, failures: Failures, notes: Failures, revise_prompt: RevisePrompt
) -> StageOutcome:
    """Drive the stage from its first draft to ``done`` or ``blocked``.

    ``failures`` runs the stage's checks and judges and returns what fails; ``notes``
    returns the reader judges' remarks on a draft that passes; ``revise_prompt`` turns a
    report into the prompt of a revise session.
    """
    failed = failures()
    for round_number in range(1, ctx.config.max_revise_rounds + 1):
        if not failed:
            break
        ctx.session(f"revise-{round_number}", revise_prompt(reports(failed)))
        failed = failures()
    if failed:
        return StageOutcome.blocked(reports(failed))

    remarks = notes()
    if remarks:
        passing = _snapshot(ctx.task_dir())
        ctx.session(POLISH_STEP, revise_prompt(reports(remarks)))
        if failures():
            _restore(ctx.task_dir(), passing)
    return StageOutcome.done()


__all__ = ["revise_until_passing", "reader_notes_report", "POLISH_STEP"]
