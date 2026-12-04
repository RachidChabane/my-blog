"""The repair prompt: a fresh session that fixes an artifact a deterministic check rejected."""
from __future__ import annotations


def build_repair_prompt(*, original_prompt: str, check_report: str) -> str:
    """Re-issue ``original_prompt`` with the failing check's output in front of it.

    The artifact the first session wrote is still on disk: the repair session edits it in
    place instead of starting over.
    """
    return (
        "REPAIR. An earlier session worked on the task below and left its output on disk,\n"
        "but a deterministic check rejects that output:\n"
        "\n"
        f"{check_report.rstrip()}\n"
        "\n"
        "Read the existing output, fix exactly what the check reports, keep everything\n"
        "that is already right, and re-run the task's own self-check until it passes. Do\n"
        "not redo the work from scratch.\n"
        "\n"
        "THE TASK, for reference:\n"
        "\n"
        f"{original_prompt}"
    )


__all__ = ["build_repair_prompt"]
