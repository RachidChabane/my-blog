"""Shared judge != author substrate for the judge gates.

Argument-rigor, editorial-quality, source-quality and source-independence are LLM-judge
gates on one substrate: a generic FAIL-CLOSED verdict parser, a frozen ``JudgeReport`` + a
VERDICT-ONLY ``judge_passes`` predicate, and ``build_judge_prompt``, the prompt of the fresh
session the engine starts for each judge. This module ships no CLI of its own.

The per-item ``required_item_fields`` are a fail-closed PRESENCE backstop ONLY -- a MISSING
required field RAISES in the parser, but a present-and-FALSE descriptive boolean (e.g.
source-quality's ``primary=false`` on a legitimately sound SECONDARY source) does NOT
auto-fail: ``judge_passes`` is VERDICT-ONLY. Each gate supplies its own verdict vocabulary +
``pass_verdict`` so the vocabularies (supported|unsupported, clean|revision_needed, each
judge's own) are never conflated. Fact-check stays OFF this substrate: its "every per-item
boolean must be true" rule is specific to it.

Consumer note: ``item_key`` + ``required_item_fields`` exist for exactly one consumer --
source-quality's ``claims`` list. Argument/editorial/independence are all ``item_key=None``
and read any informational list (``issues``/``origins``/``steelman``) from ``report.data``;
do NOT attach the presence backstop to an OPTIONAL list, because this parser RAISES on an
absent list (fail-closed).

Import-light: no top-level ``..stages`` import, no CLI -- so ``import pipeline`` never pulls
this in (``test_gate.py:test_import_pipeline_does_not_import_gate_modules`` covers it).
Reuses ``pipeline.contracts.claim_source_map.ContractError`` (one error type).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from ..contracts.claim_source_map import ContractError


@dataclass(frozen=True)
class JudgeReport:
    """A parsed judge-findings JSON, generic across the three judge gates.

    ``verdict`` is guaranteed to be one of the caller's ``verdicts``. ``items`` is the
    validated per-item list under ``item_key`` (``[]`` when ``item_key is None``); each
    entry is a raw mapping the consuming gate interprets. ``data`` is the full raw
    payload -- the escape hatch for the verdict-adjacent fields each schema carries
    (``reason``, ``strengthened_argument``, ``origins``, per-item ``note`` ...).
    """

    verdict: str
    items: list[dict]
    data: dict

    @property
    def reason(self) -> str:
        """The universal ``reason`` field (every judge schema carries one); '' if absent."""
        return str(self.data.get("reason", ""))


def _validate_item(
    entry: object, item_key: str, required_item_fields: tuple[str, ...]
) -> dict:
    """One per-item entry. FAIL-CLOSED PRESENCE backstop: the entry must be a mapping and
    must CONTAIN every name in ``required_item_fields`` (a dropped field would otherwise
    be read downstream as a falsy default). Field TYPES are NOT checked -- the substrate
    is field-type-agnostic and the per-item booleans are descriptive (the verdict, not
    the booleans, decides ``judge_passes``)."""
    if not isinstance(entry, dict):
        raise ContractError(
            f"judge {item_key} entry must be a mapping (got {type(entry).__name__})"
        )
    for field_name in required_item_fields:
        if field_name not in entry:
            raise ContractError(
                f"judge {item_key} entry missing required field {field_name!r}"
            )
    return entry


def parse_judge_findings(
    data: dict | str,
    *,
    verdicts: tuple[str, ...],
    item_key: str | None,
    required_item_fields: tuple[str, ...] = (),
) -> JudgeReport:
    """Parse a judge-findings payload (str -> ``json.loads``) into a ``JudgeReport``.

    FAIL-CLOSED -- raises ``ContractError`` on:
      - invalid JSON (a string that does not parse);
      - a non-object payload (not a JSON object / ``dict``);
      - a ``verdict`` not in ``verdicts`` (a MISSING ``verdict`` is ``None`` -> raises);
      - when ``item_key`` is set: the field is absent or not a list (fail-closed -- the
        producer MUST emit it, ``[]`` when empty);
      - when ``item_key`` is set: an entry that is not a mapping, or that is missing any
        name in ``required_item_fields``.

    When ``item_key is None`` no per-item validation runs (``items == []``); a verdict-only
    gate, or one whose informational list is scalars (e.g. ``origins``), reads that list
    from ``report.data`` itself.
    """
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except json.JSONDecodeError as exc:
            raise ContractError(f"invalid judge findings JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ContractError("judge findings must be a JSON object")

    verdict = data.get("verdict")
    if verdict not in verdicts:
        raise ContractError(
            f"judge verdict must be one of {verdicts} (got {verdict!r})"
        )

    items: list[dict] = []
    if item_key is not None:
        raw_items = data.get(item_key)
        if not isinstance(raw_items, list):
            raise ContractError(f"judge findings {item_key!r} must be a list")
        items = [
            _validate_item(entry, item_key, required_item_fields) for entry in raw_items
        ]

    return JudgeReport(verdict=verdict, items=items, data=data)


def judge_passes(report: JudgeReport, *, pass_verdict: str) -> bool:
    """VERDICT-ONLY: pass iff ``report.verdict == pass_verdict``.

    Deliberately NOT factcheck's ``all(...)`` over per-item booleans -- the per-item
    ``required_item_fields`` are a presence backstop in the parser, not a pass rule. A
    present-and-FALSE descriptive boolean (a sound SECONDARY source's ``primary=false``)
    still passes; only the judge's verdict blocks the gate. (If ``pass_verdict`` is not a
    member of the parser's ``verdicts``, every report fails -- a benign fail-closed.)
    """
    return report.verdict == pass_verdict


def build_judge_prompt(
    *,
    role: str,
    reads: tuple[str | Path, ...],
    out_path: str | Path,
    verdict_schema: str,
    mandate: str,
) -> str:
    """The complete prompt of one fresh judge session (pure, ASCII-only).

    The engine starts a new session per judge, so judge != author holds by construction:
    the judge receives this prompt and none of the author's context. ``reads`` are the
    ABSOLUTE paths the judge may open, ``mandate`` is what it decides and how, and
    ``out_path`` is the findings file it writes itself, shaped ``verdict_schema``.
    """
    read_lines = "".join(f"  - {path}\n" for path in reads)
    return (
        f"You are the {role} for a personal engineering blog. You judge work you did not\n"
        "write, and a gate reads your verdict: nobody edits it afterwards.\n"
        "\n"
        "READ ONLY these paths:\n"
        f"{read_lines}"
        "Open nothing else: no other file of the run directory, no plan, no earlier\n"
        "findings. Do not search the web; you judge what is in front of you.\n"
        "\n"
        f"{mandate.rstrip()}\n"
        "\n"
        "WRITE your findings as ONE JSON object, with the Write tool, to:\n"
        f"  {Path(out_path)}\n"
        f"shaped {verdict_schema}\n"
        "Write that file and no other. Use no emojis.\n"
    )


__all__ = [
    "JudgeReport",
    "parse_judge_findings",
    "judge_passes",
    "build_judge_prompt",
]
