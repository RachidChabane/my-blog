"""Offline unit tests for the content-engine harness: slate assembly, resume, config.

Every test runs offline: the FAKE driver (cpe's real ``state.State``, no
claude/tmux/network). No secrets. The production driver is covered in
``test_engine.py``.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
import yaml

from pipeline import (
    FakeClaudeDriver,
    PipelineConfig,
    assemble_slate,
    discover_cpe_home,
    ensure_cpe_importable,
    run,
    runner,
)
from pipeline import config as cfgmod

_PIPELINE_DIR = Path(__file__).resolve().parents[1]
_TEMPLATE = _PIPELINE_DIR / "tasks-template.yaml"
_SPINE = ["research", "select", "argue", "draft", "publish"]


@pytest.fixture
def config(tmp_path):
    """A PipelineConfig over an isolated temp repo holding the real slate template."""
    repo = tmp_path / "repo"
    (repo / "pipeline").mkdir(parents=True)
    shutil.copy(_TEMPLATE, repo / "pipeline" / "tasks-template.yaml")
    return PipelineConfig(repo_root=repo, runs_root=repo / "pipeline" / "runs")


def _read_tasks(slate):
    return yaml.safe_load(slate.tasks_path.read_text())


def _by_id(raw):
    return {t["id"]: t for t in raw["tasks"]}


# ---------------------------------------------------------------------------
# A. Slate assembly (structural invariants)
# ---------------------------------------------------------------------------


def test_template_validates_as_cpe_v2(config):
    raw = yaml.safe_load(config.template_path.read_text())
    tf = runner.validate_slate(raw)
    assert raw["version"] == 2
    assert tf.version == 2


def test_assembled_file_loads_with_zero_warnings(config, capsys):
    slate = assemble_slate("run-a2", config)
    ensure_cpe_importable()
    from claude_plan_execute import loader

    loader.load_tasks_file(slate.tasks_path)
    captured = capsys.readouterr()
    assert "Warning:" not in captured.out
    assert "Warning:" not in captured.err


def test_assemble_creates_isolated_run_dir(config):
    slate = assemble_slate("run-a3", config)
    assert slate.run_dir == config.runs_root / "run-a3"
    assert slate.tasks_path.is_file()
    assert (slate.plans_dir / "state.json").is_file()
    # nothing leaks into repo_root/plans (the build slate's dir)
    assert not (config.repo_root / "plans").exists()


def test_spine_present_and_acyclic(config):
    slate = assemble_slate("run-a4", config)
    raw = _read_tasks(slate)
    ensure_cpe_importable()
    from claude_plan_execute import deps

    order = [str(t["id"]) for t in deps.validate_dependencies(raw["tasks"])]
    for tid in _SPINE:
        assert tid in order
    assert len(order) == len(raw["tasks"])  # acyclic: every task ordered
    by_id = _by_id(raw)
    assert by_id["select"]["depends_on"] == ["research"]
    assert by_id["argue"]["depends_on"] == ["select"]   # task 3: argue between select and draft
    assert by_id["draft"]["depends_on"] == ["argue"]    # was ["select"]
    assert by_id["publish"]["depends_on"] == ["draft"]


def test_publish_is_bilingual_gated(config):
    slate = assemble_slate("run-a5", config)
    raw = _read_tasks(slate)
    # a blocked draft => publish unreachable (bilingual-or-nothing, NFR-11)
    assert _by_id(raw)["publish"]["depends_on"] == ["draft"]


def test_slate_names_only_gates_the_invariants_file_defines(config):
    """A gate the slate names but the invariants file lacks would run ungated."""
    raw = _read_tasks(assemble_slate("run-a6", config))
    defined = {
        entry["name"]
        for entry in yaml.safe_load((_PIPELINE_DIR / "invariants.yaml").read_text())
    }
    named = {gate for task in raw["tasks"] for gate in task.get("gates_extra") or []}
    assert named and named <= defined
    assert set(_by_id(raw)["argue"]["gates_extra"]) == {"argument-rigor", "source-independence"}


def test_assemble_writes_bare_worker_session_settings(config, tmp_path):
    user_settings = tmp_path / "user-settings.json"
    user_settings.write_text(
        json.dumps({"enabledPlugins": {"a@market": True, "b@market": False}}), "utf-8"
    )
    settings = runner.run_settings(user_settings)
    assert settings["disableAllHooks"] is True       # no end-of-session notification
    assert settings["autoMemoryEnabled"] is False
    assert settings["claudeMdExcludes"] == [str(runner.USER_INSTRUCTIONS_PATH)]
    assert settings["disableClaudeAiConnectors"] is True
    assert settings["enabledPlugins"] == {"a@market": False}
    assert settings["env"] == {runner.STANDARD_CONTEXT_ENV: "1"}

    slate = assemble_slate("run-a6s", config)
    written = json.loads((slate.run_dir / runner.RUN_SETTINGS_RELPATH).read_text())
    assert written["disableAllHooks"] is True


def test_run_settings_tolerate_unreadable_user_settings(tmp_path):
    assert runner.run_settings(tmp_path / "absent.json")["enabledPlugins"] == {}


def test_assemble_seeds_sticky_slate_id(config):
    slate = assemble_slate("run-a7", config)
    data = json.loads((slate.plans_dir / "state.json").read_text())
    assert data["slate_id"] == "run-a7"
    assert slate.slate_id == "run-a7"


def test_assemble_is_deterministic(config):
    # run_id is seeded only into state.json (slate_id), never into tasks.yaml,
    # so the assembled tasks.yaml is byte-identical across distinct run ids.
    a = assemble_slate("run-a8a", config)
    b = assemble_slate("run-a8b", config)
    assert a.tasks_path.read_text() == b.tasks_path.read_text()


def test_assemble_refuses_overwrite_without_flag(config):
    assemble_slate("run-a9", config)
    with pytest.raises(FileExistsError):
        assemble_slate("run-a9", config)
    # overwrite=True re-assembles in place
    assemble_slate("run-a9", config, overwrite=True)


# ---------------------------------------------------------------------------
# C. Resume (crash/restart via FAKE + real state.State)
# ---------------------------------------------------------------------------


def test_interrupt_then_resume_completes(config):
    rr = run(
        "run-c1", config,
        FakeClaudeDriver(config, interrupt_after="select"),
        resume=False,
    )
    assert not rr.result.complete
    assert set(rr.plan.done) == {"research", "select"}
    assert rr.plan.next_task == "argue"
    assert not rr.plan.complete

    rr2 = run("run-c1", config, FakeClaudeDriver(config), resume=True)
    assert rr2.result.complete
    assert set(rr2.plan.done) == set(_SPINE)
    assert rr2.plan.complete


def test_resume_reads_cpe_state_shape(config):
    rr = run(
        "run-c2", config,
        FakeClaudeDriver(config, interrupt_after="research"),
        resume=False,
    )
    data = json.loads((rr.slate.plans_dir / "state.json").read_text())
    # parity with cpe's on-disk shape, not fiction
    assert "schema_version" in data
    assert "tasks" in data
    assert data["slate_id"] == "run-c2"
    assert "research" in rr.plan.done


def test_resume_never_reassembles(config, monkeypatch):
    assemble_slate("run-c3", config)  # pre-assemble before patching

    def boom(*a, **k):
        raise AssertionError("assemble_slate must not run on resume")

    monkeypatch.setattr(runner, "assemble_slate", boom)
    rr = run("run-c3", config, FakeClaudeDriver(config), resume=True)
    assert rr.result.complete


def test_in_flight_detection(config):
    rr = run(
        "run-c4", config,
        FakeClaudeDriver(config, interrupt_after="select", leave_in_flight=True),
        resume=False,
    )
    assert rr.plan.in_flight == "select"      # mid-implement, status=implementing
    assert rr.plan.next_task == "select"      # re-drive the in-flight stage
    assert "select" not in rr.plan.done


def test_bilingual_or_nothing_blocked_draft(config):
    rr = run(
        "run-c5", config,
        FakeClaudeDriver(config, block_task="draft"),
        resume=False,
    )
    assert "draft" in rr.plan.blocked
    assert not rr.plan.complete
    assert rr.plan.next_task != "publish"
    assert "publish" not in rr.plan.done
    assert not (rr.slate.plans_dir / "task-publish").exists()
    # task 26: the fallback loop fires on the blocked draft; the fake's stub brief has no
    # fallback shortlist, so it skips+alerts immediately (no extra re-drive). Observable
    # outcome above is unchanged; a terminal ALERT.json is the new artifact.
    assert rr.alerted
    assert rr.fallback_attempts == 0
    assert (rr.slate.plans_dir / "ALERT.json").is_file()


# ---------------------------------------------------------------------------
# D. Config
# ---------------------------------------------------------------------------


def test_from_env_defaults(tmp_path, monkeypatch):
    monkeypatch.delenv(cfgmod.MODEL_ENV, raising=False)
    cfg = PipelineConfig.from_env(repo_root=tmp_path)
    assert cfg.model == "sonnet"
    assert cfg.max_revise_rounds == 2
    assert cfg.fallback_topic_attempts == 2    # OQ-14a
    assert cfg.runs_root == tmp_path / "pipeline" / "runs"
    assert cfg.template_path == tmp_path / "pipeline" / "tasks-template.yaml"
    assert cfg.invariants_path == tmp_path / "pipeline" / "invariants.yaml"


def test_discover_cpe_home(monkeypatch):
    monkeypatch.delenv(cfgmod.CPE_HOME_ENV, raising=False)
    home = discover_cpe_home()
    if home is None:
        pytest.skip("cpe console scripts not on PATH; discovery untestable here")
    assert (home / "src" / "claude_plan_execute" / "__init__.py").is_file()


def test_env_overrides(tmp_path, monkeypatch):
    monkeypatch.setenv(cfgmod.MODEL_ENV, "haiku")
    monkeypatch.setenv(cfgmod.CPE_HOME_ENV, str(tmp_path / "cpe"))
    assert discover_cpe_home() == tmp_path / "cpe"
    cfg = PipelineConfig.from_env(repo_root=tmp_path)
    assert cfg.model == "haiku"
    assert cfg.cpe_home == tmp_path / "cpe"
