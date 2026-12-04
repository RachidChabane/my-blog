"""Humanize stage — style-findings parser + the deterministic no-emoji gate.

The humanize step (writing-flow.md section 5, role 4b) is a loop the engine drives
(``pipeline/engine/essay.py``): the deterministic voice rules (``pipeline/voice/rules.py``)
and a fresh reader-judge session (``pipeline/voice/judge.py``) FLAG prose a reader would
not take for a person's (they do not rewrite), a SEPARATE revise session applies the
fixes, and the checks run again, up to ``PipelineConfig.max_revise_rounds`` times.

This module owns the DETERMINISTIC, testable parts the author session shells out to (and
that the blocking style gate reuses):

- ``parse_style_findings`` / ``style_passes`` / ``style_findings_problems`` consume the
  reader judge's findings JSON (``verdict`` + ``issues[]``); only ``clean`` passes. The
  essay style gate and the radar publish stage both re-check through
  ``style_findings_problems``.
- ``find_emoji`` / ``house_style_violations`` are the no-emoji hard rule (D-007).

Emoji scope (plan section 2.5, [MEM: emoji-detection-regex]): stdlib ``re`` has no
``\\p{Emoji_Presentation}`` and the ``regex``/``emoji`` libs are not installed, so this
uses a single astral-plane range. It guarantees ZERO false positives on text symbols
like (c) (r) (tm) -- the memory's hard requirement -- at the cost of recall: BMP emoji
(default- or VS16-presentation, e.g. U+2705 or U+26A0) are out of deterministic scope
and are caught by the reader judge. This scan is the fast backstop.
"""
from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from ..contracts.claim_source_map import ContractError

# Astral-plane emoji range (plan section 2.5). Covers emoticons, pictographs,
# transport, supplemental, extended-A and regional indicators. Single-char class so
# findall yields one entry per emoji. Deliberately excludes BMP symbols (zero-FP).
_EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF]")

# Em-dash hard rule (D-007, house_style.md section 7): the em-dash (U+2014) is banned
# outright in prose, headings, and frontmatter. A single BMP codepoint -> FULL
# deterministic recall, ZERO false positives (hyphen U+002D and en-dash U+2013 are
# NOT flagged).
_EM_DASH_RE = re.compile("—")

# FR diacritics hard rule (D-007, house_style.md section 6): deaccented word forms
# that are NEVER valid French AND never standard English words, so flagging them is
# false-positive free even when a French article quotes English source titles. Each
# maps to its correct accented spelling. Deliberately EXCLUDES forms that are valid
# English (precision, reference, debut, inference, degradation, entree, economies,
# refutation, decoupage) or a valid unaccented French word (calibre), since those can
# legitimately appear in bilingual technical prose.
_FR_DEACCENTED: dict[str, str] = {
    "fenetre": "fenêtre",
    "modele": "modèle",
    "probleme": "problème",
    "decouper": "découper",
    "piege": "piège",
    "ecart": "écart",
    "reduit": "réduit",
    "evalue": "évalue",
    "demontre": "démontre",
    "deplace": "déplace",
    "affichee": "affichée",
    "operationnel": "opérationnel",
    "reellement": "réellement",
    "desormais": "désormais",
    "moitie": "moitié",
    "penalite": "pénalité",
    "defaillance": "défaillance",
    "economie": "économie",
    "ecriture": "écriture",
    "repercute": "répercute",
    "elaguer": "élaguer",
    "plantees": "plantées",
}
_FR_DEACCENTED_RE = re.compile(
    r"\b(" + "|".join(sorted(_FR_DEACCENTED)) + r")\b", re.IGNORECASE
)

# FR scan scoping: read the frontmatter ``title`` + the body, never the rest of the
# frontmatter (``slug`` / ``translationKey`` are intentionally ASCII; source labels
# may be English). URLs are stripped from the body (a deaccented word can appear in a
# path/slug). These mirror publish.py's frontmatter split, kept local to stay
# import-light [MEM: pipeline-stages-import-light-runpy].
_FRONTMATTER_SPLIT_RE = re.compile(r"\A---\n(.*?)\n---\n?(.*)\Z", re.DOTALL)
_FM_TITLE_RE = re.compile(r"^title:\s*(.+?)\s*$", re.MULTILINE)
_URL_RE = re.compile(r"https?://\S+")
_MD_LINK_TARGET_RE = re.compile(r"\]\([^)]*\)")

# The reader judge's verdict vocabulary (distinct from the editorial APPROVED /
# NEEDS_REVISION in review.py — never conflate them; plan section 2.3).
_STYLE_VERDICTS = ("clean", "revision_needed")


@dataclass(frozen=True)
class StyleIssue:
    """One passage the reader judge flagged (its ``issues[]`` entry shape)."""

    phrase: str
    pattern: str  # what gives the passage away, in a few words
    why_ai: str
    suggested_fix: str

    def to_dict(self) -> dict[str, str]:
        return {
            "phrase": self.phrase,
            "pattern": self.pattern,
            "why_ai": self.why_ai,
            "suggested_fix": self.suggested_fix,
        }


@dataclass(frozen=True)
class StyleReport:
    """A parsed reader-judge finding set. Only ``verdict == 'clean'`` passes; a clean
    report may still list ``issues``, which are notes for the author and never block."""

    verdict: str  # clean | revision_needed
    issues: list[StyleIssue] = field(default_factory=list)
    context: str = ""
    confidence: str = ""
    summary: str = ""

    def to_dict(self) -> dict:
        return {
            "verdict": self.verdict,
            "issues": [issue.to_dict() for issue in self.issues],
            "context": self.context,
            "confidence": self.confidence,
            "summary": self.summary,
        }


def _issue_from_dict(data: object) -> StyleIssue:
    """Map one ``issues[]`` entry; tolerate missing optional fields (plan section 3.4)."""
    if not isinstance(data, dict):
        raise ContractError(f"style issue must be a mapping (got {type(data).__name__})")
    return StyleIssue(
        phrase=str(data.get("phrase", "")),
        pattern=str(data.get("pattern", "")),
        why_ai=str(data.get("why_ai", "")),
        suggested_fix=str(data.get("suggested_fix", "")),
    )


def parse_style_findings(data: dict | str) -> StyleReport:
    """Parse the raw reader-judge JSON (str -> ``json.loads``) into a ``StyleReport``.

    Raises ``ContractError`` on invalid JSON, a non-object payload, or an unknown
    ``verdict``. Optional fields (``context`` / ``confidence`` / ``summary`` and each
    issue's fields) default to empty when absent.
    """
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except json.JSONDecodeError as exc:
            raise ContractError(f"invalid style findings JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ContractError("style findings must be a JSON object")
    verdict = data.get("verdict")
    if verdict not in _STYLE_VERDICTS:
        raise ContractError(
            f"style verdict must be one of {_STYLE_VERDICTS} (got {verdict!r})"
        )
    raw_issues = data.get("issues") or []
    if not isinstance(raw_issues, list):
        raise ContractError("style findings 'issues' must be a list")
    return StyleReport(
        verdict=verdict,
        issues=[_issue_from_dict(item) for item in raw_issues],
        context=str(data.get("context", "")),
        confidence=str(data.get("confidence", "")),
        summary=str(data.get("summary", "")),
    )


def style_passes(report: StyleReport) -> bool:
    """Only a ``clean`` verdict passes; ``revision_needed`` fails."""
    return report.verdict == "clean"


def style_findings_problems(findings_text: str, lang: str) -> list[str]:
    """Problems with one language's findings JSON text (empty == clean): invalid JSON or
    an unknown verdict, or a non-clean verdict followed by one line per flagged issue."""
    try:
        report = parse_style_findings(findings_text)
    except ContractError as exc:
        return [f"{lang}: invalid style findings: {exc}"]
    if style_passes(report):
        return []
    problems = [f"{lang}: style verdict is {report.verdict!r} (not 'clean')"]
    problems.extend(f"  [{issue.pattern}] {issue.phrase}" for issue in report.issues)
    return problems


def style_notes(findings_text: str, lang: str) -> list[str]:
    """The passages a judge still remarked on in a text it found ``clean`` (one line each).

    Empty for a non-clean or unreadable findings file: those are problems, not notes.
    """
    try:
        report = parse_style_findings(findings_text)
    except ContractError:
        return []
    if not style_passes(report):
        return []
    return [
        f"{lang}: [{issue.pattern}] {issue.phrase} -- {issue.suggested_fix}"
        for issue in report.issues
    ]


def find_emoji(text: str) -> list[str]:
    """All astral-plane emoji characters in ``text`` (in order; see module docstring)."""
    return _EMOJI_RE.findall(text)


def find_em_dash(text: str) -> list[str]:
    """Every em-dash (U+2014) in ``text`` (in order; see ``_EM_DASH_RE``)."""
    return _EM_DASH_RE.findall(text)


def _fr_scannable(text: str) -> str:
    """The prose a reader sees, for the FR-diacritics scan: the frontmatter ``title``
    plus the body with URLs stripped. The rest of the frontmatter (``slug`` /
    ``translationKey`` are intentionally ASCII; source labels may be English) is
    EXCLUDED so the scan never false-positives on a deaccented-by-design slug."""
    match = _FRONTMATTER_SPLIT_RE.match(text)
    if match:
        front, body = match.group(1), match.group(2)
        title_match = _FM_TITLE_RE.search(front)
        title = title_match.group(1) if title_match else ""
    else:
        title, body = "", text
    body = _MD_LINK_TARGET_RE.sub("]", body)
    body = _URL_RE.sub("", body)
    return f"{title}\n{body}"


def fr_diacritic_violations(text: str) -> list[str]:
    """FR-only deterministic hard rule (D-007): flag deaccented word forms that are
    never valid French (and never English), so a dropped-accent draft BLOCKs. Scans
    the title + body prose only (see ``_fr_scannable``); empty == clean. Backstop to
    the draft-prompt instruction and the reader judge."""
    problems: list[str] = []
    seen: set[str] = set()
    for match in _FR_DEACCENTED_RE.finditer(_fr_scannable(text)):
        word = match.group(0).lower()
        if word in seen:
            continue
        seen.add(word)
        problems.append(
            f"fr-diacritics (D-007): {match.group(0)!r} is missing its accent "
            f"(should be {_FR_DEACCENTED[word]!r})"
        )
    return problems


def house_style_violations(text: str) -> list[str]:
    """Deterministic house-style problems (empty == clean).

    The lang-agnostic hard rules (D-007): one problem per DISTINCT emoji (no-emoji)
    and one per DISTINCT em-dash U+2014 (no-em-dash). Fuzzy voice / AI-tell judgments
    are the reader judge's job, not this scan's; FR diacritics are a separate,
    lang-scoped check (``fr_diacritic_violations``).
    """
    problems: list[str] = []
    seen: set[str] = set()
    for char in find_emoji(text):
        if char in seen:
            continue
        seen.add(char)
        problems.append(f"no-emoji (D-007): found emoji {char!r} (U+{ord(char):04X})")
    for char in find_em_dash(text):
        if char in seen:
            continue
        seen.add(char)
        problems.append(
            f"no-em-dash (D-007): found em-dash {char!r} (U+{ord(char):04X})"
        )
    return problems


# ---------------------------------------------------------------------------
# CLI: python3 -m pipeline.stages.humanize {verdict,scan}
# ---------------------------------------------------------------------------


def _cmd_verdict(args) -> int:
    try:
        text = Path(args.path).read_text(encoding="utf-8")
    except OSError as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 1
    try:
        report = parse_style_findings(text)
    except ContractError as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 1
    print(f"verdict: {report.verdict}")
    if style_passes(report):
        return 0
    for issue in report.issues:
        print(f"  [{issue.pattern}] {issue.phrase}")
    return 1


def _cmd_scan(args) -> int:
    try:
        text = Path(args.path).read_text(encoding="utf-8")
    except OSError as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 1
    problems = house_style_violations(text)
    if problems:
        for problem in problems:
            print(problem)
        return 1
    print("OK")
    return 0


def _main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(
        prog="pipeline.stages.humanize",
        description="Humanize helpers: style-findings verdict + no-emoji scan.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_verdict = sub.add_parser(
        "verdict", help="parse a reader-judge findings JSON; exit 0 iff 'clean'"
    )
    p_verdict.add_argument("path", help="path to a style findings JSON")

    p_scan = sub.add_parser(
        "scan", help="no-emoji house-style scan of a draft; exit 0 iff no violations"
    )
    p_scan.add_argument("path", help="path to a draft .md")

    args = parser.parse_args(argv)
    if args.cmd == "verdict":
        return _cmd_verdict(args)
    return _cmd_scan(args)


if __name__ == "__main__":
    raise SystemExit(_main())


__all__ = [
    "StyleIssue",
    "StyleReport",
    "parse_style_findings",
    "style_passes",
    "style_findings_problems",
    "style_notes",
    "find_emoji",
    "find_em_dash",
    "fr_diacritic_violations",
    "house_style_violations",
]
