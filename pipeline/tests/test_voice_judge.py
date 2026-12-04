"""Tests for the reader judge: its session prompt and the verdict re-check."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ..contracts.claim_source_map import ContractError
from ..stages.humanize import parse_style_findings
from ..voice.judge import (
    READER_JUDGE_MAX_ISSUES,
    READER_VERDICT_SCHEMA,
    build_reader_judge_prompt,
    reader_notes,
    reader_verdict_problems,
)
from ..voice.references import REFERENCES_MIN_READ

REPO = Path("/abs/repo")
TEXT = Path("/abs/run/plans/task-draft/draft-fr.md")
OUT = Path("/abs/run/plans/task-draft/style-fr.json")


def _prompt(lang: str = "fr") -> str:
    return build_reader_judge_prompt(repo_root=REPO, text_path=TEXT, out_path=OUT, lang=lang)


def test_prompt_is_ascii_and_deterministic():
    assert _prompt().isascii()
    assert _prompt() == _prompt()


@pytest.mark.parametrize("lang", ["fr", "en"])
def test_prompt_names_the_language_reference_dir(lang):
    text = _prompt(lang)
    assert f"/abs/repo/pipeline/voice/cache/{lang}" in text
    other = "en" if lang == "fr" else "fr"
    assert f"/abs/repo/pipeline/voice/cache/{other}" not in text


def test_prompt_names_text_house_style_out_path_and_schema():
    text = _prompt()
    assert str(TEXT) in text
    assert "/abs/repo/pipeline/house_style.md" in text
    assert str(OUT) in text
    assert READER_VERDICT_SCHEMA in text
    assert '"clean"|"revision_needed"' in text
    assert "suspicious" not in text
    assert f"at least {REFERENCES_MIN_READ} reference posts" in text
    assert f"most {READER_JUDGE_MAX_ISSUES}." in text


def test_prompt_lets_the_judge_read_three_paths_and_nothing_else():
    text = _prompt()
    listed = [line.strip() for line in text.splitlines() if line.startswith("  - /")]
    assert listed == [
        f"- {TEXT}",
        "- /abs/repo/pipeline/house_style.md",
        "- /abs/repo/pipeline/voice/cache/fr",
    ]
    assert "Open nothing else" in text
    assert "claim_source_map" not in text and "brief.md" not in text


def test_verdict_is_the_answer_for_the_whole_post_not_a_count_of_flags():
    text = _prompt()
    assert "about the post AS A WHOLE" in text
    assert "a count of flagged passages is never the verdict" in text
    assert 'With a "clean" verdict the issues are notes' in text
    assert "if and only if issues is non-empty" not in text


def test_reader_notes_are_the_issues_of_a_clean_verdict_only(tmp_path):
    issue = {"phrase": "the tie", "pattern": "heading", "suggested_fix": "name it"}
    clean = _write(tmp_path, {"verdict": "clean", "issues": [issue]})
    assert reader_notes(clean, "en") == ["en: [heading] the tie -- name it"]
    assert reader_verdict_problems(clean, "en") == []  # notes never block
    flagged = _write(tmp_path, {"verdict": "revision_needed", "issues": [issue]})
    assert reader_notes(flagged, "en") == []
    assert reader_notes(tmp_path / "absent.json", "en") == []


def test_verdict_schema_matches_what_the_parser_accepts():
    sample = {"verdict": "revision_needed", "issues": [{"phrase": "p", "pattern": "q"}]}
    assert parse_style_findings(sample).verdict == "revision_needed"
    with pytest.raises(ContractError):
        parse_style_findings({"verdict": "suspicious", "issues": []})


def _write(tmp_path: Path, payload) -> Path:
    path = tmp_path / "style-fr.json"
    path.write_text(payload if isinstance(payload, str) else json.dumps(payload), "utf-8")
    return path


def test_missing_file_is_a_problem(tmp_path):
    problems = reader_verdict_problems(tmp_path / "style-fr.json", "fr")
    assert len(problems) == 1
    assert "missing reader-judge findings" in problems[0]
    assert problems[0].startswith("fr:")


def test_invalid_json_is_a_problem(tmp_path):
    problems = reader_verdict_problems(_write(tmp_path, "{not json"), "fr")
    assert len(problems) == 1 and "invalid style findings" in problems[0]


def test_unknown_verdict_is_a_problem(tmp_path):
    problems = reader_verdict_problems(_write(tmp_path, {"verdict": "suspicious"}), "en")
    assert len(problems) == 1
    assert problems[0].startswith("en:") and "invalid style findings" in problems[0]


def test_revision_needed_lists_the_issues(tmp_path):
    payload = {
        "verdict": "revision_needed",
        "issues": [
            {"phrase": "It is worth noting", "pattern": "filler opener"},
            {"phrase": "In conclusion", "pattern": "announced close"},
        ],
    }
    problems = reader_verdict_problems(_write(tmp_path, payload), "fr")
    assert problems[0] == "fr: style verdict is 'revision_needed' (not 'clean')"
    assert "  [filler opener] It is worth noting" in problems
    assert "  [announced close] In conclusion" in problems


def test_clean_returns_no_problem(tmp_path):
    assert reader_verdict_problems(_write(tmp_path, {"verdict": "clean", "issues": []}), "fr") == []
