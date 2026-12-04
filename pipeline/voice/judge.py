"""The reader judge: a fresh session that reads a draft as a blog reader would.

The judge tunes its ear on the human-written reference posts (``references.py``), then
answers one question about the draft: would a regular reader of those blogs take this for
a person writing about something they worked through? It never checks facts or citations;
those have their own gates. The verdict is its answer for the post as a whole; ``issues``
are the passages that weaken it, and on a ``clean`` verdict they are notes that never
block. Its findings file keeps the shape ``stages/humanize.py`` parses (``verdict`` +
``issues[]``), and only ``clean`` passes.

``build_reader_judge_prompt`` renders the judge session's prompt (pure, ASCII-only);
``reader_verdict_problems`` reads a findings file and delegates to
``style_findings_problems``, the one blocking re-check the essay style gate and the radar
publish stage share.
"""
from __future__ import annotations

from pathlib import Path

from ..gate.judge import build_judge_prompt
from ..stages.humanize import style_findings_problems, style_notes
from .references import REFERENCES_MIN_READ, references_dir

READER_JUDGE_ROLE = "reader judge"
READER_JUDGE_MAX_ISSUES = 8
READER_VERDICT_SCHEMA = (
    '{"verdict": "clean"|"revision_needed", "issues": [{"phrase": "<the passage, '
    'quoted from the text>", "pattern": "<what gives it away, in a few words>", '
    '"why_ai": "<why a reader stops believing a person wrote it>", "suggested_fix": '
    '"<what to change, described; not replacement wording>"}], "summary": "..."}'
)


def build_reader_judge_prompt(
    *, repo_root: Path, text_path: Path, out_path: Path, lang: str
) -> str:
    """The prompt of one language's reader-judge session.

    ``text_path`` holds the finished post in ``lang`` and nothing else: the judge never
    sees the other language, the brief, the claim->source map or earlier findings.
    """
    repo_root = Path(repo_root)
    house_style = repo_root / "pipeline" / "house_style.md"
    refs = references_dir(repo_root) / lang
    mandate = (
        f"The first path is one finished post in '{lang}'; the second is the blog's house\n"
        "style; the third is a directory of reference posts (personal engineering blogs,\n"
        "written by people).\n"
        f"- First read at least {REFERENCES_MIN_READ} reference posts to tune your ear, then\n"
        "  read the post once, straight through, the way a subscriber would.\n"
        "- Answer ONE question about the post AS A WHOLE: would a regular reader of those\n"
        "  blogs take it for a person writing about something they worked through, or\n"
        "  for generated text? Do NOT check facts, citations, or the argument.\n"
        '- That answer is the verdict: "clean" when the post as a whole reads as a\n'
        '  person\'s, "revision_needed" when as a whole it reads as generated. A post\n'
        "  people write has rough passages too: a few of them do not change the answer,\n"
        "  and a count of flagged passages is never the verdict.\n"
        "- In issues, quote the passages that most pull the post toward 'generated' (a\n"
        "  title that reads like a headline feed, a sentence shape that keeps coming\n"
        "  back, a paragraph that relays a source in the source's order, a stance\n"
        "  announced instead of taken, a section that exists because sections like it\n"
        "  always exist, French that follows English word order), most damaging first,\n"
        f"  at most {READER_JUDGE_MAX_ISSUES}.\n"
        '- With a "clean" verdict the issues are notes the author may act on; with\n'
        '  "revision_needed" they are what must change. An empty list is normal,\n'
        "  and a flag you would not defend to the author is left out. What the house\n"
        "  style itself asks for is never a flag.\n"
    )
    return build_judge_prompt(
        role=READER_JUDGE_ROLE,
        reads=(text_path, house_style, refs),
        out_path=out_path,
        verdict_schema=READER_VERDICT_SCHEMA,
        mandate=mandate,
    )


def reader_notes(findings_path: Path, lang: str) -> list[str]:
    """What one language's reader judge still remarked on in a text it found clean."""
    try:
        text = Path(findings_path).read_text(encoding="utf-8")
    except OSError:
        return []
    return style_notes(text, lang)


def reader_verdict_problems(findings_path: Path, lang: str) -> list[str]:
    """Problems for one language's reader-judge findings file (empty == clean)."""
    try:
        text = Path(findings_path).read_text(encoding="utf-8")
    except OSError:
        return [
            f"{lang}: missing reader-judge findings ({Path(findings_path).name}) -- "
            "the reader judge did not run"
        ]
    return style_findings_problems(text, lang)


__all__ = [
    "READER_JUDGE_ROLE",
    "READER_VERDICT_SCHEMA",
    "build_reader_judge_prompt",
    "reader_notes",
    "reader_verdict_problems",
]
