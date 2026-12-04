"""Offline tests for the argue stage: the G1 argument-rigor gate and the two judge prompts.

Deterministic MECHANISM only (mirrors test_gate.py) -- no live LLM, no network, no secret.
The verdict PARSER is proven in test_judge_substrate.py; here we prove the GATE WIRING (the
argument verdict vocabulary + pass_verdict='defensible' + the 3 block paths) end-to-end via
subprocess, and what each judge prompt lets its judge read and asks it to decide.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from pipeline import build_argument_judge_prompt, build_independence_judge_prompt

_REPO_ROOT = Path(__file__).resolve().parents[2]
_ARGUE_DIR = Path("/abs/repo/pipeline/runs/run-1/plans/task-argue")
_THESIS = _ARGUE_DIR / "thesis.json"
_SOURCES = _ARGUE_DIR / "sources.json"
_ARGUMENT = _ARGUE_DIR / "argument.json"
_INDEPENDENCE = _ARGUE_DIR / "independence.json"


def _cli(run_dir: Path) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONPATH": str(_REPO_ROOT)}
    return subprocess.run(
        [sys.executable, "-m", "pipeline.gate.argument", "--run-dir", str(run_dir)],
        capture_output=True, text=True, env=env,
    )


def _write_argument(tmp_path: Path, text: str) -> Path:
    d = tmp_path / "plans" / "task-argue"
    d.mkdir(parents=True, exist_ok=True)
    (d / "argument.json").write_text(text, encoding="utf-8")
    return tmp_path


_DEFENSIBLE = '{"verdict": "defensible", "reason": "survives the attack"}'
_WEAK = '{"verdict": "weak", "reason": "unfalsifiable / says nothing non-obvious"}'


def test_argument_gate_passes_on_defensible(tmp_path):
    rd = _write_argument(tmp_path, _DEFENSIBLE)
    ok = _cli(rd)
    assert ok.returncode == 0, ok.stdout + ok.stderr
    assert "OK" in ok.stdout


def test_argument_gate_blocks_on_weak(tmp_path):
    rd = _write_argument(tmp_path, _WEAK)
    bad = _cli(rd)
    assert bad.returncode == 1
    assert "argument verdict is" in bad.stdout and "weak" in bad.stdout


def test_argument_gate_blocks_on_missing(tmp_path):
    (tmp_path / "plans").mkdir(parents=True)  # no task-argue/argument.json
    miss = _cli(tmp_path)
    assert miss.returncode == 1
    assert "missing argument.json" in miss.stdout


def test_argument_gate_blocks_on_unparseable(tmp_path):
    rd = _write_argument(tmp_path, '{"verdict": "bogus"}')  # not in ARGUMENT_VERDICTS
    bad = _cli(rd)
    assert bad.returncode == 1
    assert "invalid argument findings" in bad.stdout


def _argument_prompt() -> str:
    return build_argument_judge_prompt(thesis_path=_THESIS, out_path=_ARGUMENT)


def _independence_prompt() -> str:
    return build_independence_judge_prompt(sources_path=_SOURCES, out_path=_INDEPENDENCE)


def test_argue_prompts_deterministic_and_ascii():
    for build in (_argument_prompt, _independence_prompt):
        assert build() == build()
        assert build().isascii()  # D-007: no emoji in the prompt itself


def test_argument_judge_prompt_substrings():
    prompt = _argument_prompt()
    for needle in [
        str(_THESIS),
        str(_ARGUMENT),
        "argument-rigor judge",
        "STEELMAN", "STRONGEST ATTACK", "RECONCILE",
        "strengthened_argument",                 # in the verdict schema
        '"verdict": "defensible"|"weak"',        # the verdict vocabulary
        "THESIS AS A CLAIM",                     # mandate boundary (G1 != G3)
        "nobody edits it afterwards",            # the verdict is the judge's alone
    ]:
        assert needle in prompt, f"argument judge prompt missing {needle!r}"


def test_independence_judge_prompt_substrings():
    prompt = _independence_prompt()
    for needle in [
        str(_SOURCES),
        str(_INDEPENDENCE),
        "source-independence judge",
        '"verdict": "independent"|"single_origin"',
        "is a COUNT, not independence",
    ]:
        assert needle in prompt, f"independence judge prompt missing {needle!r}"


def test_each_argue_judge_reads_only_its_own_payload():
    """Judge isolation: neither judge is pointed at the brief, the candidates file or the
    other judge's files -- the engine hands each one a payload built for it."""
    argument, independence = _argument_prompt(), _independence_prompt()
    assert str(_SOURCES) not in argument and str(_INDEPENDENCE) not in argument
    assert str(_THESIS) not in independence and str(_ARGUMENT) not in independence
    for prompt in (argument, independence):
        assert "brief.md" not in prompt and "candidates.json" not in prompt
        assert "Open nothing else" in prompt
