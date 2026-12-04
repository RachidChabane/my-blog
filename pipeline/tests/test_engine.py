"""Offline tests for the direct engine: sessions, checks, judges, driver, stage programs.

No ``claude``, no tmux, no network: a scripted ``SessionRunner`` stands in for the model
and writes the files a real session would. The deterministic side is real -- the stage
CLIs run as subprocesses on the committed fixtures, the state file is cpe's ``State``,
and the commit runs in a temp git repository.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml

from pipeline.config import PipelineConfig, ensure_cpe_importable
from pipeline.engine import essay
from pipeline.engine.checks import Gate, load_gates, run_gate, run_module
from pipeline.engine.driver import DirectDriver, changed_files, commit_files
from pipeline.engine.judges import JUDGED_LEDGER_NAME, Judge, run_stale_judges
from pipeline.engine.revise import reader_notes_report
from pipeline.engine.session import (
    LIMIT_MAX_WAITS,
    SessionRequest,
    SessionResult,
    TmuxSessionRunner,
    limit_wait_seconds,
)
from pipeline.engine.stage import StageContext, StageOutcome
from pipeline.radar import program as radar_program
from pipeline.runner import assemble_slate, load_slate, resume_point

_PIPELINE_DIR = Path(__file__).resolve().parents[1]
_FIXTURES = Path(__file__).resolve().parent / "fixtures"
_CLEAN = '{"verdict": "clean", "issues": []}'
_FLAGGED = '{"verdict": "revision_needed", "issues": [{"phrase": "p", "pattern": "q"}]}'


class ScriptedSessions:
    """A ``SessionRunner`` that runs a per-label callback and records every label."""

    def __init__(self, script: dict | None = None) -> None:
        self.script = script or {}
        self.labels: list[str] = []
        self.prompts: dict[str, str] = {}

    def run(self, request: SessionRequest) -> SessionResult:
        self.labels.append(request.label)
        self.prompts[request.label] = request.prompt
        action = self.script.get(request.label)
        if action is not None:
            action()
        return SessionResult(completed=True, text="")

    def count(self, label: str) -> int:
        return self.labels.count(label)


@pytest.fixture
def config(tmp_path):
    repo = tmp_path / "repo"
    (repo / "pipeline").mkdir(parents=True)
    shutil.copy(_PIPELINE_DIR / "tasks-template.yaml", repo / "pipeline" / "tasks-template.yaml")
    return PipelineConfig(repo_root=repo, runs_root=repo / "pipeline" / "runs")


def _ctx(config, run_dir, task_id, sessions, gate_names=()):
    return StageContext(
        config=config,
        run_dir=run_dir,
        task_id=task_id,
        sessions=sessions,
        gate_names=list(gate_names),
    )


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _invariants(config, gates: dict[str, str]) -> None:
    _write(
        config.invariants_path,
        yaml.safe_dump([{"name": name, "command": cmd} for name, cmd in gates.items()]),
    )


# --------------------------------------------------------------------------- session


def test_limit_wait_defaults_when_the_reset_time_is_unknown():
    now = datetime(2026, 12, 4, 12, 0, tzinfo=UTC)
    assert limit_wait_seconds(None, now=now) == 30 * 60
    assert limit_wait_seconds("not a date", now=now) == 30 * 60


def test_limit_wait_runs_to_the_reset_plus_margin_and_is_clamped():
    now = datetime(2026, 12, 4, 12, 0, tzinfo=UTC)
    assert limit_wait_seconds("2026-12-04T13:00:00+00:00", now=now) == 62 * 60
    assert limit_wait_seconds("2026-12-04T11:00:00+00:00", now=now) == 60       # past: floor
    assert limit_wait_seconds("2026-12-06T12:00:00+00:00", now=now) == 6 * 3600  # far: ceiling


_LIMIT_NOTICE = "You've hit your session limit - resets 7pm (Europe/Paris)"


def _patch_cpe(monkeypatch, outcomes: list[tuple[int, str]]) -> list[dict]:
    """Make cpe's transport return ``(exit_code, last_text)`` per call, in order."""
    ensure_cpe_importable()
    from claude_plan_execute import claude as cpe_claude

    calls: list[dict] = []

    def fake_run_claude(prompt, **kwargs):
        outcome = outcomes[min(len(calls), len(outcomes) - 1)]
        calls.append({"prompt": prompt, **kwargs})
        return outcome

    monkeypatch.setattr(cpe_claude, "run_claude", fake_run_claude)
    return calls


def _request(tmp_path) -> SessionRequest:
    return SessionRequest(
        label="draft:author", prompt="write", cwd=tmp_path, usage_path=tmp_path / "usage.jsonl"
    )


def test_tmux_runner_passes_model_cwd_ledger_and_label(config, tmp_path, monkeypatch):
    calls = _patch_cpe(monkeypatch, [(0, "done")])
    result = TmuxSessionRunner(config).run(_request(tmp_path))
    assert result.completed
    assert len(calls) == 1
    call = calls[0]
    assert call["model"] == "sonnet" and call["backend"] == "tmux"
    assert call["cwd"] == tmp_path and call["phase"] == "draft:author"
    assert call["usage_jsonl_path"] == tmp_path / "usage.jsonl"
    assert call["timeout_minutes"] == config.max_minutes_per_session


def test_tmux_runner_waits_out_a_subscription_limit_then_retries(config, tmp_path, monkeypatch):
    calls = _patch_cpe(monkeypatch, [(1, _LIMIT_NOTICE), (0, "done")])
    from claude_plan_execute import claude as cpe_claude

    # cpe reads the reset time off the notice; pin what it returns to keep the clock out
    monkeypatch.setattr(cpe_claude, "_parse_reset_at", lambda text: "2026-12-04T18:00:00+00:00")
    slept: list[float] = []
    now = datetime(2026, 12, 4, 17, 0, tzinfo=UTC)
    runner = TmuxSessionRunner(config, sleep=slept.append, clock=lambda: now)
    assert runner.run(_request(tmp_path)).completed
    assert len(calls) == 2
    assert slept == [62 * 60]  # until the reset the notice gives, plus the margin


def test_tmux_runner_does_not_wait_on_an_ordinary_failure(config, tmp_path, monkeypatch):
    calls = _patch_cpe(monkeypatch, [(1, "error 1429 while fetching a page")])
    slept: list[float] = []
    result = TmuxSessionRunner(config, sleep=slept.append).run(_request(tmp_path))
    assert not result.completed and len(calls) == 1 and slept == []


def test_tmux_runner_gives_up_after_the_wait_budget(config, tmp_path, monkeypatch):
    calls = _patch_cpe(monkeypatch, [(1, _LIMIT_NOTICE)])
    slept: list[float] = []
    runner = TmuxSessionRunner(
        config, sleep=slept.append, clock=lambda: datetime(2026, 12, 4, tzinfo=UTC)
    )
    assert not runner.run(_request(tmp_path)).completed
    assert len(calls) == LIMIT_MAX_WAITS + 1


# --------------------------------------------------------------------------- checks


def test_run_module_reports_exit_code_and_output(tmp_path):
    repo_root = _PIPELINE_DIR.parent
    ok = run_module(
        repo_root, tmp_path, "brief", "pipeline.stages.select", "validate-brief",
        str(_FIXTURES / "brief.valid.md"),
    )
    assert ok.ok, ok.output
    bad = run_module(
        repo_root, tmp_path, "brief", "pipeline.stages.select", "validate-brief",
        str(tmp_path / "absent.md"),
    )
    assert not bad.ok and bad.report().startswith("[brief]\n")


def test_run_gate_runs_in_the_run_dir_with_the_repo_importable(tmp_path):
    repo_root = _PIPELINE_DIR.parent
    _write(tmp_path / "marker", "x")
    gate = Gate("probe", 'test -f marker && python3 -c "import pipeline"')
    assert run_gate(repo_root, tmp_path, gate).ok
    assert not run_gate(repo_root, tmp_path, Gate("probe", "test -f absent")).ok


def test_load_gates_keeps_the_asked_order_and_refuses_an_unknown_name(tmp_path):
    path = _write(
        tmp_path / "invariants.yaml",
        yaml.safe_dump([{"name": "a", "command": "true"}, {"name": "b", "command": "false"}]),
    )
    assert [g.name for g in load_gates(path, ["b", "a"])] == ["b", "a"]
    with pytest.raises(KeyError):
        load_gates(path, ["a", "missing"])


# --------------------------------------------------------------------------- judges


def _judge(tmp_path) -> Judge:
    return Judge(
        name="reader-fr",
        prompt="judge it",
        inputs=(tmp_path / "plans" / "task-draft" / "draft-fr.md",),
        outputs=(tmp_path / "plans" / "task-draft" / "style-fr.json",),
    )


def test_a_judge_runs_once_then_only_when_its_input_changes(config, tmp_path):
    judge = _judge(tmp_path)
    _write(judge.inputs[0], "v1")
    sessions = ScriptedSessions(
        {"draft:judge-reader-fr": lambda: _write(judge.outputs[0], _CLEAN)}
    )
    ctx = _ctx(config, tmp_path, "draft", sessions)

    assert run_stale_judges(ctx, [judge]) == ["reader-fr"]
    assert run_stale_judges(ctx, [judge]) == []          # same input: the verdict stands
    _write(judge.inputs[0], "v2")
    assert run_stale_judges(ctx, [judge]) == ["reader-fr"]
    assert sessions.count("draft:judge-reader-fr") == 2
    assert "reader-fr" in json.loads((ctx.task_dir() / JUDGED_LEDGER_NAME).read_text())


def test_a_stale_verdict_is_deleted_before_the_judge_reruns(config, tmp_path):
    judge = _judge(tmp_path)
    _write(judge.inputs[0], "v1")
    _write(judge.outputs[0], _CLEAN)  # a verdict nobody recorded an input hash for
    run_stale_judges(_ctx(config, tmp_path, "draft", ScriptedSessions()), [judge])
    assert not judge.outputs[0].exists()  # the silent judge left nothing: the gate fails closed


def test_a_judge_that_writes_no_findings_gets_one_retry(config, tmp_path):
    judge = _judge(tmp_path)
    _write(judge.inputs[0], "v1")
    sessions = ScriptedSessions(
        {"draft:judge-reader-fr-retry-1": lambda: _write(judge.outputs[0], _CLEAN)}
    )
    run_stale_judges(_ctx(config, tmp_path, "draft", sessions), [judge])
    assert sessions.labels == ["draft:judge-reader-fr", "draft:judge-reader-fr-retry-1"]


# --------------------------------------------------------------------------- driver


def _programs(calls: list[str], *, block: str | None = None) -> dict:
    def make(task_id: str):
        def program(ctx: StageContext) -> StageOutcome:
            calls.append(task_id)
            if task_id == block:
                return StageOutcome.blocked("gate said no")
            return StageOutcome.done()

        return program

    return {tid: make(tid) for tid in ("research", "select", "argue", "draft", "publish")}


def test_driver_runs_every_task_in_order_and_marks_them_done(config):
    slate = assemble_slate("run-d1", config)
    calls: list[str] = []
    driver = DirectDriver(config, _programs(calls), sessions=ScriptedSessions())
    result = driver.run_slate(slate, resume=False)
    assert result.complete and result.exit_code == 0
    assert calls == ["research", "select", "argue", "draft", "publish"]
    assert resume_point(slate, config).complete


def test_driver_stops_at_a_blocked_task_and_records_why(config):
    slate = assemble_slate("run-d2", config)
    calls: list[str] = []
    driver = DirectDriver(config, _programs(calls, block="draft"), sessions=ScriptedSessions())
    result = driver.run_slate(slate, resume=False)
    assert not result.complete
    assert calls == ["research", "select", "argue", "draft"]  # publish never runs
    plan = resume_point(slate, config)
    assert plan.blocked == ["draft"] and "publish" not in plan.done
    state = json.loads((slate.plans_dir / "state.json").read_text())
    assert state["tasks"]["draft"]["block_reason"] == "gate said no"


def test_driver_resume_skips_done_tasks_and_does_not_rerun_a_blocked_one(config):
    slate = assemble_slate("run-d3", config)
    calls: list[str] = []
    DirectDriver(config, _programs(calls, block="argue"), sessions=ScriptedSessions()).run_slate(
        slate, resume=False
    )
    calls.clear()
    reloaded = load_slate("run-d3", config)
    result = DirectDriver(config, _programs(calls), sessions=ScriptedSessions()).run_slate(
        reloaded, resume=True
    )
    assert not result.complete and calls == []  # the fallback policy owns a blocked task


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(repo), check=True, capture_output=True, text=True
    ).stdout


@pytest.fixture
def git_repo(config):
    repo = config.repo_root
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "test@example.invalid")
    _git(repo, "config", "user.name", "Test")
    _write(repo / "README.md", "x")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "init")
    return repo


def test_changed_files_lists_modified_and_untracked_under_the_paths_only(git_repo):
    _write(git_repo / "src" / "content" / "a.md", "article")
    _write(git_repo / "scratch.txt", "not content")
    assert changed_files(git_repo, ("src/content", "pipeline/memory")) == {"src/content/a.md"}


def test_commit_files_commits_exactly_the_files_given(git_repo):
    _write(git_repo / "src" / "content" / "a.md", "article")
    _write(git_repo / "src" / "content" / "b.md", "someone else's draft")
    assert commit_files(git_repo, {"src/content/a.md"}, "content(publish): x")
    assert _git(git_repo, "show", "--name-only", "--format=", "HEAD").split() == [
        "src/content/a.md"
    ]
    assert "src/content/b.md" in _git(git_repo, "status", "--short", "-uall")
    before = _git(git_repo, "rev-parse", "HEAD")
    assert not commit_files(git_repo, set(), "content(publish): x")
    assert _git(git_repo, "rev-parse", "HEAD") == before


def _publishing_programs(config) -> dict:
    programs = _programs([])

    def publish(ctx: StageContext) -> StageOutcome:
        _write(config.repo_root / "src" / "content" / "articles" / "x.en.md", "body")
        return StageOutcome.done()

    programs["publish"] = publish
    return programs


def test_driver_commits_what_publish_wrote_and_leaves_earlier_edits_alone(config, git_repo):
    """An edit the owner had in progress under src/content is not swept into the commit."""
    _write(git_repo / "src" / "content" / "journal" / "wip.md", "owner draft")
    slate = assemble_slate("run-d4", config)
    DirectDriver(
        config,
        _publishing_programs(config),
        commit={"publish": ("src/content",)},
        sessions=ScriptedSessions(),
    ).run_slate(slate, resume=False)
    assert _git(git_repo, "log", "-1", "--format=%s").strip() == "content(publish): FR + EN article"
    assert _git(git_repo, "show", "--name-only", "--format=", "HEAD").split() == [
        "src/content/articles/x.en.md"
    ]
    assert "src/content/journal/wip.md" in _git(git_repo, "status", "--short", "-uall")


def test_driver_blocks_the_task_when_its_program_or_commit_raises(config):
    """No git repository here, so the commit fails: the task blocks, the run does not crash."""
    slate = assemble_slate("run-d5", config)
    result = DirectDriver(
        config,
        _publishing_programs(config),
        commit={"publish": ("src/content",)},
        sessions=ScriptedSessions(),
    ).run_slate(slate, resume=False)
    assert not result.complete
    state = json.loads((slate.plans_dir / "state.json").read_text())
    assert state["tasks"]["publish"]["status"] == "blocked"
    assert "CalledProcessError" in state["tasks"]["publish"]["block_reason"]


# --------------------------------------------------------------------------- essay programs


def _real_repo_config(tmp_path) -> PipelineConfig:
    """The real repo for the stage CLIs, a temp runs dir and a temp invariants file."""
    return PipelineConfig(
        repo_root=_PIPELINE_DIR.parent,
        runs_root=tmp_path / "runs",
        invariants_path=tmp_path / "invariants.yaml",
    )


def test_research_repairs_once_when_the_candidates_file_is_invalid(tmp_path):
    cfg = _real_repo_config(tmp_path)
    run_dir = tmp_path / "run"
    candidates = run_dir / "plans" / "task-research" / "candidates.json"
    sessions = ScriptedSessions(
        {
            "research:author": lambda: _write(candidates, "{not json"),
            "research:repair-1": lambda: shutil.copy(
                _FIXTURES / "candidates.valid.json", candidates
            ),
        }
    )
    assert essay.research(_ctx(cfg, run_dir, "research", sessions)).ok
    assert sessions.labels == ["research:author", "research:repair-1"]
    assert "REPAIR" in sessions.prompts["research:repair-1"]


def test_research_blocks_when_the_repair_also_fails(tmp_path):
    cfg = _real_repo_config(tmp_path)
    outcome = essay.research(_ctx(cfg, tmp_path / "run", "research", ScriptedSessions()))
    assert not outcome.ok and "[candidates]" in outcome.reason


def _seed_select_and_research(run_dir: Path) -> None:
    _write(
        run_dir / "plans" / "task-research" / "candidates.json",
        (_FIXTURES / "candidates.valid.json").read_text(encoding="utf-8"),
    )
    _write(
        run_dir / "plans" / "task-select" / "brief.md",
        (_FIXTURES / "brief.valid.md").read_text(encoding="utf-8"),
    )


def test_argue_hands_each_judge_its_own_payload_and_gates_on_their_files(tmp_path):
    cfg = _real_repo_config(tmp_path)
    run_dir = tmp_path / "run"
    _seed_select_and_research(run_dir)
    argue_dir = run_dir / "plans" / "task-argue"
    _invariants(
        cfg,
        {
            "argument-rigor": "grep -q defensible plans/task-argue/argument.json",
            "source-independence": "grep -q independent plans/task-argue/independence.json",
        },
    )
    sessions = ScriptedSessions(
        {
            "argue:judge-argument": lambda: _write(
                argue_dir / "argument.json", '{"verdict": "defensible"}'
            ),
            "argue:judge-independence": lambda: _write(
                argue_dir / "independence.json", '{"verdict": "single_origin"}'
            ),
        }
    )
    ctx = _ctx(cfg, run_dir, "argue", sessions, ("argument-rigor", "source-independence"))
    outcome = essay.argue(ctx)

    assert sessions.labels == ["argue:judge-argument", "argue:judge-independence"]
    thesis = json.loads((argue_dir / "thesis.json").read_text())
    assert thesis["angle"] and thesis["claim_skeleton"] and thesis["lesson"] is False
    sources = json.loads((argue_dir / "sources.json").read_text())
    assert len(sources) >= 2 and all(s["url"] and s["excerpt"] for s in sources)
    assert str(argue_dir / "thesis.json") in sessions.prompts["argue:judge-argument"]
    assert str(argue_dir / "sources.json") in sessions.prompts["argue:judge-independence"]
    # the independence judge said single_origin: the stage blocks and names the gate
    assert not outcome.ok and "[source-independence]" in outcome.reason
    assert "[argument-rigor]" not in outcome.reason


def _write_valid_draft(run_dir: Path) -> None:
    draft_dir = run_dir / "plans" / "task-draft"
    for name, fixture in (
        ("draft-fr.md", "draft-fr.valid.md"),
        ("draft-en.md", "draft-en.valid.md"),
        ("claim_source_map.json", "claim_source_map.complete.json"),
    ):
        _write(draft_dir / name, (_FIXTURES / fixture).read_text(encoding="utf-8"))


_DRAFT_GATES = {
    "style-fr": "grep -q '\"clean\"' plans/task-draft/style-fr.json",
    "style-en": "grep -q '\"clean\"' plans/task-draft/style-en.json",
    "factcheck-en": "test -f plans/task-draft/factcheck-en.json",
    "editorial-quality": "test -f plans/task-draft/editorial.json",
}
_ALL_DRAFT_JUDGES = [
    "draft:judge-evidence",
    "draft:judge-editorial",
    "draft:judge-reader-fr",
    "draft:judge-reader-en",
]


def _draft_script(run_dir: Path, *, fr_verdicts: list[str]) -> dict:
    """Judges that all pass, except the FR reader, which returns ``fr_verdicts`` in turn."""
    draft_dir = run_dir / "plans" / "task-draft"
    remaining = list(fr_verdicts)

    def evidence() -> None:
        for name in ("factcheck-fr.json", "factcheck-en.json", "source_quality.json"):
            _write(draft_dir / name, "{}")

    def revise_fr() -> None:
        path = draft_dir / "draft-fr.md"
        path.write_text(path.read_text(encoding="utf-8") + "\nUne phrase de plus.\n", "utf-8")

    return {
        "draft:author": lambda: _write_valid_draft(run_dir),
        "draft:judge-evidence": evidence,
        "draft:judge-editorial": lambda: _write(draft_dir / "editorial.json", "{}"),
        "draft:judge-reader-fr": lambda: _write(draft_dir / "style-fr.json", remaining.pop(0)),
        "draft:judge-reader-en": lambda: _write(draft_dir / "style-en.json", _CLEAN),
        "draft:revise-1": revise_fr,
        "draft:revise-2": revise_fr,
    }


def test_draft_passes_first_time_with_one_author_and_four_judges(tmp_path):
    cfg = _real_repo_config(tmp_path)
    run_dir = tmp_path / "run"
    _seed_select_and_research(run_dir)
    _invariants(cfg, _DRAFT_GATES)
    sessions = ScriptedSessions(_draft_script(run_dir, fr_verdicts=[_CLEAN]))
    outcome = essay.draft(_ctx(cfg, run_dir, "draft", sessions, tuple(_DRAFT_GATES)))
    assert outcome.ok, outcome.reason
    assert sessions.labels == ["draft:author", *_ALL_DRAFT_JUDGES]
    evidence = json.loads((run_dir / "plans" / "task-draft" / "evidence.json").read_text())
    assert evidence["sources"] and evidence["claims"]["fr"] and evidence["claims"]["en"]


def test_draft_revise_reruns_only_the_judge_whose_text_changed(tmp_path):
    cfg = _real_repo_config(tmp_path)
    run_dir = tmp_path / "run"
    _seed_select_and_research(run_dir)
    _invariants(cfg, _DRAFT_GATES)
    sessions = ScriptedSessions(_draft_script(run_dir, fr_verdicts=[_FLAGGED, _CLEAN]))
    outcome = essay.draft(_ctx(cfg, run_dir, "draft", sessions, tuple(_DRAFT_GATES)))
    assert outcome.ok, outcome.reason
    assert sessions.labels == [
        "draft:author",
        *_ALL_DRAFT_JUDGES,
        "draft:revise-1",
        "draft:judge-reader-fr",  # only the FR text moved
    ]
    assert "[style-fr]" in sessions.prompts["draft:revise-1"]


def test_draft_blocks_after_the_revise_round_cap(tmp_path):
    cfg = _real_repo_config(tmp_path)
    run_dir = tmp_path / "run"
    _seed_select_and_research(run_dir)
    _invariants(cfg, _DRAFT_GATES)
    sessions = ScriptedSessions(
        _draft_script(run_dir, fr_verdicts=[_FLAGGED] * (cfg.max_revise_rounds + 1))
    )
    outcome = essay.draft(_ctx(cfg, run_dir, "draft", sessions, tuple(_DRAFT_GATES)))
    assert not outcome.ok and "[style-fr]" in outcome.reason
    revises = [label for label in sessions.labels if label.startswith("draft:revise-")]
    assert revises == [f"draft:revise-{n}" for n in range(1, cfg.max_revise_rounds + 1)]
    assert sessions.count("draft:judge-reader-fr") == cfg.max_revise_rounds + 1
    assert sessions.count("draft:judge-reader-en") == 1


_CLEAN_WITH_NOTE = (
    '{"verdict": "clean", "issues": [{"phrase": "the tie", "pattern": "heading", '
    '"suggested_fix": "name it"}]}'
)


def _polish_setup(tmp_path, *, fr_verdicts: list[str]):
    cfg = _real_repo_config(tmp_path)
    run_dir = tmp_path / "run"
    _seed_select_and_research(run_dir)
    _invariants(cfg, _DRAFT_GATES)
    script = _draft_script(run_dir, fr_verdicts=fr_verdicts)
    script["draft:polish"] = script["draft:revise-1"]  # the polish edits the FR draft
    sessions = ScriptedSessions(script)
    return _ctx(cfg, run_dir, "draft", sessions, tuple(_DRAFT_GATES)), sessions


def test_a_clean_draft_with_reader_notes_gets_one_polish_session(tmp_path):
    ctx, sessions = _polish_setup(tmp_path, fr_verdicts=[_CLEAN_WITH_NOTE, _CLEAN])
    assert essay.draft(ctx).ok
    assert sessions.labels == [
        "draft:author", *_ALL_DRAFT_JUDGES, "draft:polish", "draft:judge-reader-fr"
    ]
    assert "passes every gate" in sessions.prompts["draft:polish"]
    assert "fr: [heading] the tie -- name it" in sessions.prompts["draft:polish"]
    assert "Une phrase de plus." in (ctx.task_dir() / "draft-fr.md").read_text("utf-8")


def test_a_polish_that_breaks_the_draft_is_undone_and_the_stage_still_passes(tmp_path):
    ctx, sessions = _polish_setup(tmp_path, fr_verdicts=[_CLEAN_WITH_NOTE, _FLAGGED])
    assert essay.draft(ctx).ok
    assert sessions.count("draft:polish") == 1
    stage = ctx.task_dir()
    assert "Une phrase de plus." not in (stage / "draft-fr.md").read_text("utf-8")
    assert json.loads((stage / "style-fr.json").read_text())["verdict"] == "clean"
    assert reader_notes_report(stage)  # the verdict that passed is back, notes and all
    assert not ctx.failed_gates()


def test_draft_judges_never_read_a_structurally_invalid_draft(tmp_path):
    cfg = _real_repo_config(tmp_path)
    run_dir = tmp_path / "run"
    _seed_select_and_research(run_dir)
    _invariants(cfg, _DRAFT_GATES)
    sessions = ScriptedSessions()  # the author writes nothing
    outcome = essay.draft(_ctx(cfg, run_dir, "draft", sessions, tuple(_DRAFT_GATES)))
    assert not outcome.ok and "[draft-validate]" in outcome.reason
    assert not any(label.startswith("draft:judge-") for label in sessions.labels)


# --------------------------------------------------------------------------- radar programs


def _radar_entry() -> dict:
    from pipeline.tests.test_radar import _valid_entry

    return _valid_entry()


def test_radar_candidates_need_two_sourced_excerpts(tmp_path):
    path = tmp_path / "radar-candidates.json"
    assert radar_program.candidates_problems(path)  # absent
    source = {"label": "l", "url": "https://a.example/x", "date": "2026-12-01", "excerpt": "e"}
    _write(path, json.dumps([{"topic_id": "t", "sources": [source]}]))
    assert "needs >= 2 sources" in radar_program.candidates_problems(path)[0]
    _write(path, json.dumps({"candidates": [{"topic_id": "t", "sources": [source, source]}]}))
    assert radar_program.candidates_problems(path) == []


def test_radar_draft_gives_each_reader_judge_one_language_only(tmp_path):
    cfg = _real_repo_config(tmp_path)  # `check` only reads the repo (worn headings)
    run_dir = tmp_path / "run"
    draft_dir = run_dir / "plans" / "task-draft"
    entry = _radar_entry()
    sessions = ScriptedSessions(
        {
            "draft:author": lambda: _write(draft_dir / "entry.json", json.dumps(entry)),
            "draft:judge-reader-fr": lambda: _write(draft_dir / "style-fr.json", _CLEAN),
            "draft:judge-reader-en": lambda: _write(draft_dir / "style-en.json", _CLEAN),
        }
    )
    outcome = radar_program.draft(_ctx(cfg, run_dir, "draft", sessions))
    assert outcome.ok, outcome.reason
    assert sessions.labels == ["draft:author", "draft:judge-reader-fr", "draft:judge-reader-en"]
    fr_text = (draft_dir / "reader-fr.md").read_text(encoding="utf-8")
    assert entry["title_fr"] in fr_text and entry["title_en"] not in fr_text
    assert str(draft_dir / "reader-fr.md") in sessions.prompts["draft:judge-reader-fr"]
    assert "entry.json" not in sessions.prompts["draft:judge-reader-fr"]
