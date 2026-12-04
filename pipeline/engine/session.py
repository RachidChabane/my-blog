"""One interactive Claude session per request, on the subscription pool.

``SessionRunner`` is the seam between the stage programs and the model. The production
``TmuxSessionRunner`` drives one interactive ``claude`` TUI through cpe's ``run_claude``
transport (tmux backend, so the session bills to the subscription) and appends one row
per session to the stage's ``usage.jsonl`` ledger.

A session's return value is advisory. A stage decides whether a step succeeded by
checking the artifact the session was asked to write, never by trusting the reply.
"""
from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Protocol

from ..config import PipelineConfig, ensure_cpe_importable

TMUX_BACKEND = "tmux"
USAGE_LEDGER_NAME = "usage.jsonl"

# How long to wait when the subscription limit is hit and the reset time is unknown,
# the bounds applied to a known reset time, and how many waits one session may take.
LIMIT_DEFAULT_WAIT = timedelta(minutes=30)
LIMIT_MIN_WAIT = timedelta(minutes=1)
LIMIT_MAX_WAIT = timedelta(hours=6)
LIMIT_SAFETY_MARGIN = timedelta(minutes=2)
LIMIT_MAX_WAITS = 4

# cpe's own short retries for transient API rate limits (60s, then 120s).
TRANSIENT_RATE_LIMIT_RETRIES = 2


@dataclass(frozen=True)
class SessionRequest:
    """One prompt for one fresh session."""

    label: str          # ledger phase, e.g. "draft:author" or "draft:judge-reader-fr"
    prompt: str
    cwd: Path           # the run dir; its .claude/settings.json configures the session
    usage_path: Path    # the stage's usage.jsonl


@dataclass(frozen=True)
class SessionResult:
    completed: bool     # the session ended with its completion marker
    text: str


class SessionRunner(Protocol):
    def run(self, request: SessionRequest) -> SessionResult:
        ...


def limit_wait_seconds(reset_at: str | None, *, now: datetime) -> float:
    """Seconds to sleep before retrying after a usage limit (pure)."""
    if not reset_at:
        return LIMIT_DEFAULT_WAIT.total_seconds()
    try:
        reset = datetime.fromisoformat(reset_at)
    except (TypeError, ValueError):
        return LIMIT_DEFAULT_WAIT.total_seconds()
    if reset.tzinfo is None:
        reset = reset.replace(tzinfo=UTC)
    wait = reset - now + LIMIT_SAFETY_MARGIN
    return min(max(wait, LIMIT_MIN_WAIT), LIMIT_MAX_WAIT).total_seconds()


class TmuxSessionRunner:
    """Production runner: one interactive ``claude`` session per request."""

    def __init__(
        self,
        config: PipelineConfig,
        *,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self.config = config
        self._sleep = sleep
        self._clock = clock

    def run(self, request: SessionRequest) -> SessionResult:
        ensure_cpe_importable()
        from claude_plan_execute import claude as cpe_claude

        request.usage_path.parent.mkdir(parents=True, exist_ok=True)
        for _ in range(LIMIT_MAX_WAITS + 1):
            reset_at: str | None = None
            try:
                code, text = cpe_claude.run_claude(
                    request.prompt,
                    model=self.config.model,
                    effort=self.config.effort,
                    max_turns=0,  # print-backend knob; the tmux backend ignores it
                    timeout_minutes=self.config.max_minutes_per_session,
                    skip_permissions=self.config.skip_permissions,
                    verbose=False,
                    max_rate_limit_retries=TRANSIENT_RATE_LIMIT_RETRIES,
                    usage_jsonl_path=request.usage_path,
                    phase=request.label,
                    backend=TMUX_BACKEND,
                    cwd=request.cwd,
                )
                limited = bool(cpe_claude._last_run("rate_limited", False))
            except cpe_claude.ClaudeUsageLimitError as exc:
                code, text, limited, reset_at = 1, "", True, exc.reset_at
            if not limited:
                return SessionResult(completed=code == 0, text=text)
            wait = limit_wait_seconds(reset_at, now=self._clock())
            print(
                f"  [{request.label}] subscription limit hit; waiting {wait / 60:.0f} min",
                flush=True,
            )
            self._sleep(wait)
        return SessionResult(completed=False, text="subscription limit: waits exhausted")


__all__ = [
    "SessionRequest",
    "SessionResult",
    "SessionRunner",
    "TmuxSessionRunner",
    "limit_wait_seconds",
    "USAGE_LEDGER_NAME",
]
