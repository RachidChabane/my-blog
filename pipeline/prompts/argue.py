"""Prompt builders for the ARGUE stage (G1 argument-rigor + G4 source-independence).

The engine starts two fresh judge sessions before any prose exists, each on a payload file
it builds itself:

- the argument-rigor judge reads the brief's thesis (angle + claim skeleton), steelmans it,
  mounts the strongest attack, reconciles, and writes ``plans/task-argue/argument.json``;
- the source-independence judge reads the chosen candidate's cited sources and writes
  ``plans/task-argue/independence.json``.

A 'weak' or 'single_origin' verdict blocks the stage, and the run falls back to the next
topic. MANDATE BOUNDARY: the argument judge rates the THESIS AS A CLAIM, not the craft of
an article (that is the editorial judge, after the draft).

Pure functions; ASCII-only (D-007); paths ABSOLUTE. ``build_judge_prompt`` is imported
lazily so ``import pipeline`` pulls no ``pipeline.gate.*`` module.
"""
from __future__ import annotations

from pathlib import Path

ARGUMENT_SCHEMA = (
    '{"verdict": "defensible"|"weak", "steelman": "...", '
    '"strongest_attack": "...", "reconciliation": "...", '
    '"strengthened_argument": "...", "reason": "..."}'
)
INDEPENDENCE_SCHEMA = (
    '{"verdict": "independent"|"single_origin", "origins": ["..."], "reason": "..."}'
)


def build_argument_judge_prompt(*, thesis_path: Path, out_path: Path) -> str:
    """The argument-rigor judge's prompt. ``thesis_path`` holds the angle + claim skeleton."""
    from ..gate.judge import build_judge_prompt  # lazy: keep prompts import-light

    mandate = (
        "The file holds a THESIS that is about to be written up as a bilingual article:\n"
        "its angle, each claim statement with its source_ids, and whether this is a\n"
        "lesson. There is no drafted prose yet. Pressure-test the thesis:\n"
        "- STEELMAN it: state its strongest, most precise form.\n"
        "- Mount the STRONGEST ATTACK: is the thesis wrong, weak, trivially true, aging\n"
        "  badly, or does it say nothing non-obvious as a CLAIM? Pick the single most\n"
        "  damaging objection and make it as hard as it can be.\n"
        "- RECONCILE: decide whether the thesis survives that attack; if it does, give\n"
        "  the STRENGTHENED form the draft will use (strengthened_argument).\n"
        'The verdict is "weak" IF AND ONLY IF the strongest attack WINS, or the thesis is\n'
        "unfalsifiable or trivially true (nothing a reader could disagree with).\n"
        'Otherwise "defensible".\n'
        "MANDATE BOUNDARY: judge the THESIS AS A CLAIM (true, defensible, non-trivial),\n"
        "not the craft of an article that does not exist yet. Do not withhold\n"
        "'defensible' for writing-quality reasons, and do not pass a hollow thesis\n"
        "because it could be written well.\n"
        "LESSON: when the file says lesson is true, the thesis is the lesson's central\n"
        "EXPLANATORY claim -- the framing it teaches as correct where most introductions\n"
        "go wrong. Judge that claim by the same standard; 'this is educational content'\n"
        "is neither a pass nor a fail.\n"
    )
    return build_judge_prompt(
        role="argument-rigor judge",
        reads=(thesis_path,),
        out_path=out_path,
        verdict_schema=ARGUMENT_SCHEMA,
        mandate=mandate,
    )


def build_independence_judge_prompt(*, sources_path: Path, out_path: Path) -> str:
    """The source-independence judge's prompt. ``sources_path`` holds the cited sources."""
    from ..gate.judge import build_judge_prompt  # lazy: keep prompts import-light

    mandate = (
        "The file holds the sources one article will cite: label, url, date and captured\n"
        "excerpt of each. '>= 2 sources' is a COUNT, not independence: two echoes of one\n"
        "press release are one source.\n"
        "- Decide whether the sources are genuinely INDEPENDENT or share ONE ORIGIN: the\n"
        "  same wire story, press release, paper or vendor statement re-run across\n"
        "  outlets (distinct URLs, even distinct hosts, but one origin). A source that\n"
        "  only restates another is that other's origin; one that adds its own\n"
        "  measurement, analysis or first-hand report is its own.\n"
        '- The verdict is "single_origin" if and only if the load-bearing sourcing traces\n'
        '  to a single origin; otherwise "independent".\n'
        "- Record the distinct origins you identify in origins.\n"
    )
    return build_judge_prompt(
        role="source-independence judge",
        reads=(sources_path,),
        out_path=out_path,
        verdict_schema=INDEPENDENCE_SCHEMA,
        mandate=mandate,
    )


__all__ = [
    "build_argument_judge_prompt",
    "build_independence_judge_prompt",
    "ARGUMENT_SCHEMA",
    "INDEPENDENCE_SCHEMA",
]
