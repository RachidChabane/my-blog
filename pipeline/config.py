"""Configuration + cpe discovery/bootstrap for the content engine.

Pure stdlib at module top — there is intentionally NO ``claude_plan_execute``
import here, so this module parses and ``PipelineConfig`` constructs even when
cpe is not yet importable. The engine uses cpe as a library (its tmux session
transport and its state file), reached lazily via ``ensure_cpe_importable()``
(called by the runner, the engine and the pytest conftest), never at import time.
"""
from __future__ import annotations

import os
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

CPE_HOME_ENV = "CLAUDE_PLAN_EXECUTE_HOME"
MODEL_ENV = "PIPELINE_MODEL"
DEFAULT_MODEL = "sonnet"


def _env_truthy(value: str | None) -> bool:
    """Parse a boolean env var (``1``/``true``/``yes``/``on`` -> True; else False).

    Mirrors ``pause.is_paused``'s truthy set so the engine reads env flags one way.
    """
    return (value or "").strip().lower() in {"1", "true", "yes", "on"}


def discover_cpe_home() -> Path | None:
    """Locate the cpe checkout containing ``src/claude_plan_execute/__init__.py``.

    Env override (``CLAUDE_PLAN_EXECUTE_HOME``) wins. Otherwise resolve the
    ``claude-plan-execute`` console script on PATH — a symlink into the cpe
    repo — via ``realpath`` and walk its parents for the ``src/claude_plan_execute``
    package. Returns ``None`` when cpe cannot be located.
    """
    env = os.environ.get(CPE_HOME_ENV)
    if env:
        return Path(env)
    exe = shutil.which("claude-plan-execute")
    if not exe:
        return None
    real = Path(exe).resolve()
    for parent in real.parents:
        if (parent / "src" / "claude_plan_execute" / "__init__.py").is_file():
            return parent
    return None


def ensure_cpe_importable() -> None:
    """Make ``import claude_plan_execute`` succeed offline, with no install.

    Tries the import; on failure, inserts ``discover_cpe_home()/src`` at the
    front of ``sys.path`` and retries. Raises a ``RuntimeError`` naming
    ``CPE_HOME_ENV`` if cpe still cannot be imported. Idempotent.
    """
    try:
        import claude_plan_execute  # noqa: F401
        return
    except ImportError:
        pass
    home = discover_cpe_home()
    if home is not None:
        src = str(home / "src")
        if src not in sys.path:
            sys.path.insert(0, src)
    try:
        import claude_plan_execute  # noqa: F401
    except ImportError as exc:
        raise RuntimeError(
            "claude_plan_execute is not importable. Install/symlink the cpe "
            "console scripts on PATH, or set "
            f"{CPE_HOME_ENV}=<cpe checkout containing src/claude_plan_execute>."
        ) from exc


@dataclass(frozen=True)
class PipelineConfig:
    """Resolved knobs for one editorial run.

    Derived paths (``runs_root``, ``template_path``, ``invariants_path``) are filled in
    ``__post_init__``; ``cpe_home`` is discovered by ``from_env()`` -- so nothing runs
    ``shutil.which`` or freezes ``cwd`` at import time.
    """

    repo_root: Path
    runs_root: Path | None = None
    template_path: Path | None = None
    invariants_path: Path | None = None    # the gate definitions the slate's gates name
    cpe_home: Path | None = None
    skip_permissions: bool = True          # unattended runs
    model: str = DEFAULT_MODEL             # every session of a run; PIPELINE_MODEL overrides
    effort: str = "medium"
    max_minutes_per_session: int = 45      # one session's wall-clock cap
    max_revise_rounds: int = 2             # draft revise sessions before the draft blocks
    fallback_topic_attempts: int = 2       # OQ-14a -- next-topic re-drives after a block
    embedder: str = "shared-multilingual"  # OQ-5 seam name only
    # Scheduling (M-5, task 28). schedule_state_dir holds the gitignored runtime
    # ledgers/flags (heartbeat.jsonl, alerts.jsonl, schedule.json, cron.log);
    # derived under repo_root in __post_init__ when left None.
    schedule_state_dir: Path | None = None
    # owner knob: MISSED/STALLED grace window (usage-limit sleeps stay benign)
    schedule_grace_hours: int = 6
    # M-14 notification channels (post-secret; off unless the env var is set).
    # alert_webhook_url -> WebhookAlertSink (ALERT_WEBHOOK_URL); uptime_ping_url ->
    # external dead-man's-switch pinged on a healthy beat (UPTIME_PING_URL).
    alert_webhook_url: str | None = None
    uptime_ping_url: str | None = None
    # M-13 deploy push: after a run-to-completion, push the publish commit so CI
    # (Pages deploy + reindex) fires. OFF by default -- tests/CI never push; the
    # runner opts in with PIPELINE_GIT_PUSH=1 once it has push credentials.
    git_push: bool = False
    git_remote: str = "origin"
    git_branch: str = "main"

    def __post_init__(self) -> None:
        object.__setattr__(self, "repo_root", Path(self.repo_root))
        runs = self.runs_root
        object.__setattr__(
            self,
            "runs_root",
            self.repo_root / "pipeline" / "runs" if runs is None else Path(runs),
        )
        tmpl = self.template_path
        object.__setattr__(
            self,
            "template_path",
            self.repo_root / "pipeline" / "tasks-template.yaml"
            if tmpl is None
            else Path(tmpl),
        )
        object.__setattr__(
            self,
            "invariants_path",
            self.repo_root / "pipeline" / "invariants.yaml"
            if self.invariants_path is None
            else Path(self.invariants_path),
        )
        object.__setattr__(
            self,
            "schedule_state_dir",
            self.repo_root / "pipeline" / "schedule" / "state"
            if self.schedule_state_dir is None
            else Path(self.schedule_state_dir),
        )
        if self.cpe_home is not None:
            object.__setattr__(self, "cpe_home", Path(self.cpe_home))

    @classmethod
    def from_env(cls, repo_root: Path | str | None = None) -> PipelineConfig:
        """Build a config from the environment + discovery.

        ``PIPELINE_MODEL`` overrides the model of every session (default
        ``DEFAULT_MODEL``); ``cpe_home`` is resolved via discovery (which honors
        ``CLAUDE_PLAN_EXECUTE_HOME``). No config file is read.
        """
        root = Path(repo_root) if repo_root is not None else Path.cwd()
        return cls(
            repo_root=root,
            cpe_home=discover_cpe_home(),
            model=os.environ.get(MODEL_ENV) or DEFAULT_MODEL,
            alert_webhook_url=os.environ.get("ALERT_WEBHOOK_URL") or None,
            uptime_ping_url=os.environ.get("UPTIME_PING_URL") or None,
            git_push=_env_truthy(os.environ.get("PIPELINE_GIT_PUSH")),
            git_remote=os.environ.get("PIPELINE_GIT_REMOTE") or "origin",
            git_branch=os.environ.get("PIPELINE_GIT_BRANCH") or "main",
        )
