"""Prompt builders for the DRAFT stage (writing-flow.md section 3 roles 3/4/4b).

The engine runs the stage as separate sessions, one prompt each:

- ``build_draft_prompt``: the author writes FR + EN and the claim->source map, then runs
  the deterministic self-checks until they pass.
- ``build_evidence_judge_prompt``: one fresh judge does the fact-check (per language) and
  the source-quality judgment from the claims and excerpts alone.
- ``build_editorial_judge_prompt``: one fresh judge rates the finished EN article.
- the reader judges come from ``pipeline.voice.judge.build_reader_judge_prompt``.
- ``build_revise_prompt``: a fresh author session fixes what the gates reported.

All are pure functions of their inputs; ASCII-only (no emoji, D-007); all paths are
ABSOLUTE and shell-outs use ``PYTHONPATH={repo_root} python3 -m ...``.
"""
from __future__ import annotations

from pathlib import Path


def _draft_paths(run_dir: Path) -> dict[str, Path]:
    draft_dir = run_dir / "plans" / "task-draft"
    return {
        "brief": run_dir / "plans" / "task-select" / "brief.md",
        "argument": run_dir / "plans" / "task-argue" / "argument.json",
        "draft_fr": draft_dir / "draft-fr.md",
        "draft_en": draft_dir / "draft-en.md",
        "csm": draft_dir / "claim_source_map.json",
        "style_fr": draft_dir / "style-fr.json",
        "style_en": draft_dir / "style-en.json",
        "factcheck_fr": draft_dir / "factcheck-fr.json",
        "factcheck_en": draft_dir / "factcheck-en.json",
        "editorial": draft_dir / "editorial.json",
        "source_quality": draft_dir / "source_quality.json",  # task 5: G2 findings
    }


def _cmd(repo_root: Path, tail: str) -> str:
    """A ``PYTHONPATH={repo_root} python3 -m ...`` shell-out line."""
    return f"PYTHONPATH={repo_root} python3 -m {tail}"


def _draft_section(repo_root: Path, run_dir: Path) -> str:
    p = _draft_paths(run_dir)
    house_style = repo_root / "pipeline" / "house_style.md"
    rubric = repo_root / "pipeline" / "difficulty_rubric.md"
    return (
        f"1. READ your inputs:\n"
        f"   - the brief: {p['brief']}\n"
        f"     (topic, angle, outline, and the claim skeleton with its source_ids)\n"
        f"   - the surviving argument: {p['argument']}\n"
        "     (the argument-rigor judge's reconciliation and strengthened_argument -- the thesis\n"
        "     that survived steelman/attack/reconcile). Let the strengthened_argument SHAPE the\n"
        "     draft's one load-bearing claim; do not re-derive a weaker version of it.\n"
        f"   - the house style: {house_style}\n"
        f"     (voice, the no emoji rule, AI-tell avoidance, citation + parity rules)\n"
        f"   - the difficulty rubric: {rubric}\n"
        "     (the SINGLE fixed 1-5 scale every article is rated against -- a level must\n"
        "     mean the same degree of difficulty across the whole blog; rate against the\n"
        "     rubric's anchors, never by ad-hoc judgment)\n"
        "\n"
        "2. DRAFT both languages as parallel outputs of one topic+sources -- this is\n"
        "   not a raw machine translation; each is idiomatic in its own language.\n"
        "   Write French as a French engineer writes: restructure for French syntax, use\n"
        "   native technical register and connectors, and never transliterate the English\n"
        "   clause order or calque idioms (no 'un defaut robuste' for 'a robust default').\n"
        "   FR and EN share the argument, the numbers, and the source_ids -- not the\n"
        "   sentence shapes (house_style.md section 6).\n"
        "   In French, every accent is mandatory and load-bearing: write the correct\n"
        "   accents on EVERY word -- in the title and the section headings as well as\n"
        "   the body. 'modele', 'fenetre', 'probleme', 'decouper' are misspellings; the\n"
        "   slug is the ONLY field that is deliberately ASCII. A dropped accent fails\n"
        "   the deterministic style gate.\n"
        f"   Write:\n"
        f"     {p['draft_fr']}\n"
        f"     {p['draft_en']}\n"
        "   Each MUST begin with a YAML frontmatter fence with the author-time keys:\n"
        "     lang: fr            # 'fr' for draft-fr.md, 'en' for draft-en.md\n"
        "     translationKey: <IDENTICAL for both languages -- the bilingual join, NFR-11>\n"
        "     slug: <localized slug>\n"
        "     title: <localized title>\n"
        "     tags: [1-3 ids from the controlled tag vocabulary]\n"
        f"       # Tags are a CLOSED vocabulary, NOT free text. READ\n"
        f"       # {repo_root}/src/content/tags/index.json and choose 1-3 ids that\n"
        "       # ALREADY exist there. NEVER invent a new tag. fr and en MUST carry\n"
        "       # the SAME ids (a tag id is shared across languages; only its label\n"
        "       # differs). An out-of-vocabulary tag, or a localized id, fails the\n"
        "       # production build.\n"
        "     category: <one of: essays | explainers | briefings | lessons>\n"
        "       # essays = an argued/opinion take (your position, defended);\n"
        "       # explainers = a technical how-it-works deep dive (mechanisms, trade-offs,\n"
        "       #   measured results); briefings = a timely short field note on what changed;\n"
        "       # lessons = RESERVED for lesson-mode runs (see LESSON MODE below): use it\n"
        "       #   if and only if the brief's chosen_topic_id starts with 'lesson-'.\n"
        "       # Choose the SINGLE best-fitting category; it is identical for fr and en.\n"
        "     difficulty: <integer 1-5>\n"
        "       # Rate the FINISHED article against the difficulty rubric read in step 1\n"
        "       # (pipeline/difficulty_rubric.md): prerequisite knowledge, conceptual\n"
        "       # density, math/code depth. Rate the article AS WRITTEN, not the topic's\n"
        "       # reputation; when torn between two levels choose the HIGHER. IDENTICAL\n"
        "       # for fr and en (one rating per article; the gate enforces parity).\n"
        "   TITLE: one idea in one clause, short enough to say aloud (house_style.md\n"
        "   section 2). A title that joins two facts with a comma and a conjunction, or\n"
        "   that needs a semicolon, is two titles: keep the one the piece is about.\n"
        "   Then the body. The first paragraph says what you think and why the reader\n"
        "   should care, in its first sentence (the reading-surface derives the dek from\n"
        "   this first block and truncates near 180 chars, so the block stands alone).\n"
        "   It never defines the subject or describes the field.\n"
        "   WRITE IT THE WAY YOU WOULD TELL A COLLEAGUE (house_style.md section 1). You\n"
        "   worked through these sources; say what you make of them. The piece carries\n"
        "   ONE argument the reader could disagree with, anchored in at least one\n"
        "   concrete number, command, or named failure mode. A reader who already\n"
        "   skimmed the sources must still learn something: the stance, the connection\n"
        "   the sources do not make, the second-order consequence, what you would do.\n"
        "   A paragraph that only relays a source is cut or shrunk to one sentence of\n"
        "   evidence under a point that is yours.\n"
        "   CITATIONS FOLLOW THE POINT. Make your point in your own sentence and put the\n"
        "   [sN] after the fact it rests on. Name a source in the prose only when who\n"
        "   said it matters to the argument, and once: after that the [sN] is enough.\n"
        "   Cite a source once per paragraph. Every NUMBER carries its [sN] from a\n"
        "   captured source -- never an unsourced figure, not even from your own work\n"
        "   (house_style.md section 4). A judgment of yours needs no label and no\n"
        "   citation: a sentence without [sN] is read as yours.\n"
        "\n"
        "   SHAPE: the argument decides the sections, never a template (house_style.md\n"
        "   section 5). '## ' (depth-2) headings label the contents rail; write them for\n"
        "   THIS piece and reuse none from earlier pieces (the style gate blocks a\n"
        "   heading that recent publications already used). A short briefing may have no\n"
        "   heading at all. Most pieces are prose and code and need nothing else. The\n"
        "   renderer also understands the constructs below; each belongs in a piece only\n"
        "   when the content has that shape, and no piece needs one:\n"
        "   - CALLOUT: a blockquote whose FIRST line is a GitHub-alert marker alone --\n"
        "     '> [!NOTE]', '> [!TIP]', '> [!IMPORTANT]', '> [!WARNING]', '> [!CAUTION]' --\n"
        "     then '> ' body lines, for a real caveat the reader must not miss. Markers\n"
        "     stay in ENGLISH in both languages; the body is in the article's language.\n"
        "   - VERDICT PAIR: a '> [!CONFIRMED]' blockquote IMMEDIATELY followed (one blank\n"
        "     line) by a '> [!INFERRED]' one renders as an evidence-vs-inference card,\n"
        "     for the one place where that split IS the point of the piece. CONFIRMED\n"
        "     carries its [sN]; INFERRED is SOURCE-FREE BY CONSTRUCTION -- no [sN], and\n"
        "     never a claim->source-map entry.\n"
        "   - TABLE: a GFM table (ASCII-hyphen alignment row, e.g. '---:' right, ':--:'\n"
        "     center) for a comparison across several dimensions, not for a list two\n"
        "     sentences handle.\n"
        "   PLACEMENT + PARITY: the article's FIRST block is always the lead paragraph\n"
        "   (the dek is derived from it), so a construct NEVER opens the body -- it sits\n"
        "   inside a section, after the lead. Inside any callout body or table cell the\n"
        "   house rules still hold (no em-dash, no emoji; every French construct keeps its\n"
        "   accents). FR and EN are parallel: author the SAME constructs in both languages,\n"
        "   and any [sN] a construct adds must appear in BOTH (the review gate enforces an\n"
        "   identical cited-source set across the pair).\n"
        "   LENGTH + DEPTH (category-aware; length is EARNED by substance, never\n"
        "   padding): an essay or explainer typically runs 1200-1800 words; a briefing\n"
        "   500-800. Whatever the length, the piece carries a contestable thesis,\n"
        "   concrete mechanisms or commands, at least one named failure mode, and every\n"
        "   load-bearing number cited [sN]. It also meets the strongest objection to its\n"
        "   thesis, fairly, at the point in the argument where a reader would raise it;\n"
        "   an objection needs no section of its own.\n"
        "\n"
        "   LESSON MODE -- applies if and only if the brief's chosen_topic_id starts\n"
        "   with 'lesson-' (a no-news day; the research stage pulled the next entry\n"
        "   from the balanced lesson backlog). A Lesson TEACHES one specific subject;\n"
        "   it must not read as a news summary. Overrides for this mode:\n"
        "     - category: lessons (both languages).\n"
        "     - The lead paragraph states what the reader will UNDERSTAND or be able\n"
        "       to DO by the end (the brief's angle is the lesson's central\n"
        "       explanatory claim -- the framing most introductions get wrong; that\n"
        "       claim is your contestable thesis, so the rigor gates still bite).\n"
        "     - Build concepts IN ORDER: each section assumes only what earlier\n"
        "       sections established. Track calibration: an ml-fundamentals lesson\n"
        "       assumes little background and adds rigor gradually (difficulty\n"
        "       typically 1-2); an agentic lesson is for a fluent practitioner and\n"
        "       goes deep (difficulty typically 3-5). Rate against the rubric as\n"
        "       always.\n"
        "     - At least one DIAGRAM: a fenced code block (``` ... ```) drawing the\n"
        "       core mechanism as a labelled ASCII schema (boxes/arrows), with a\n"
        "       one-line caption in prose right below the fence. Two diagrams when\n"
        "       the subject has both a structure and a flow. Same diagrams in both\n"
        "       languages (labels translated).\n"
        "     - End with a quiz section header ('## Quiz' / '## Quiz' in fr too):\n"
        "       3-5 questions that test UNDERSTANDING (not recall of phrasings).\n"
        "       Wrap each answer so readers can self-test before revealing:\n"
        "         <details><summary>(the question)</summary>(the answer, with the\n"
        "         reasoning in one or two sentences)</details>\n"
        "       Questions are plain text in the summary; no markdown inside the\n"
        "       HTML block beyond inline code.\n"
        "     - Worked examples beat abstractions: trace at least one concrete\n"
        "       example with real numbers or a real command sequence.\n"
        "     - Citations still apply: every load-bearing claim/number cites [sN]\n"
        "       from the captured sources (docs, papers, tutorials).\n"
        "\n"
        f"3. PRODUCE the claim->source map (task-24 contract): {p['csm']}\n"
        "   Add a claim {lang, claim, source_id, excerpt_span?} for EVERY load-bearing\n"
        "   claim in EACH language, covering EVERY skeleton source_id in BOTH languages;\n"
        "   sources[] carries the captured excerpts from the brief/candidates. Reuse the\n"
        "   same source_id values the brief's claim skeleton uses; do not mint new ids --\n"
        "   otherwise review check computes every skeleton id as uncovered.\n"
        "   CITATION CONVENTION: source_ids are 's' plus digits (e.g. s1), cited inline in\n"
        "   the body as [s1]. The grounding gate keys its dangling-citation check on\n"
        "   exactly that [sN] shape. A fact-checker will read each claim against its\n"
        "   excerpt alone: a claim states what the excerpt states (its figures, its\n"
        "   attribution, its scope) and nothing the excerpt does not carry.\n"
    )


def _review_section(repo_root: Path, run_dir: Path) -> str:
    draft_validate = _cmd(repo_root, f"pipeline.stages.draft validate --run-dir {run_dir}")
    review_check = _cmd(repo_root, f"pipeline.stages.review check --run-dir {run_dir}")
    return (
        "4. REVIEW self-gate (role 4) -- run BOTH and fix until both pass:\n"
        f"     {draft_validate}\n"
        f"     {review_check}\n"
        "   review check MUST print '## Verdict: APPROVED' (not\n"
        "   '## Verdict: NEEDS_REVISION'). It enforces that the claim->source map is\n"
        "   COMPLETE: every skeleton source_id is covered in both fr and en, and fr/en\n"
        "   cover the SAME set (NFR-11 parity).\n"
    )


def _voice_rules_section(repo_root: Path, run_dir: Path) -> str:
    p = _draft_paths(run_dir)
    scan_fr = _cmd(repo_root, f"pipeline.stages.humanize scan {p['draft_fr']}")
    scan_en = _cmd(repo_root, f"pipeline.stages.humanize scan {p['draft_en']}")
    rules_fr = _cmd(
        repo_root, f"pipeline.voice.rules check {p['draft_fr']} --collection articles --lang fr"
    )
    rules_en = _cmd(
        repo_root, f"pipeline.voice.rules check {p['draft_en']} --collection articles --lang en"
    )
    return (
        "5. VOICE RULES (deterministic: title shape, opinion-marker and attribution\n"
        "   counts, a citation repeated inside a paragraph, a heading recent pieces\n"
        "   already used, no emoji, no em-dash). Fix the drafts until all four print OK:\n"
        f"       {scan_fr}\n"
        f"       {scan_en}\n"
        f"       {rules_fr}\n"
        f"       {rules_en}\n"
        "   A rule is met by writing the sentence a person would have written, never by\n"
        "   swapping the counted word for a synonym.\n"
    )


_AFTER_YOU = (
    "AFTER YOU: fresh judges you never talk to read the result -- a reader judge per\n"
    "language (does it read as written by a person), a fact-checker (does each excerpt\n"
    "support its claim), a source-quality judge, and an editorial judge (non-obvious,\n"
    "sound structure, earns its length). Do not dispatch sub-agents, do not judge your\n"
    "own work and do not write any findings file: write so they pass on the first read.\n"
)

_HYGIENE = (
    "Use no emojis anywhere (D-007). PRIVACY / SECRET HYGIENE (FR-D3): no secrets,\n"
    "private-repo internals, internal codenames, or third-party personal data in\n"
    "either draft or in any field.\n"
)


def build_draft_prompt(*, repo_root: Path, run_dir: Path) -> str:
    """The author session: write both drafts + the map, then pass the self-checks."""
    repo_root = Path(repo_root)
    run_dir = Path(run_dir)
    return (
        "STAGE: Draft (writing-flow.md section 3 roles 3/4/4b, section 5).\n"
        "\n"
        f"You run with cwd = the run dir, INSIDE the repo at repo_root: {repo_root}\n"
        "Use that ABSOLUTE repo_root for repo files; never cwd-relative.\n"
        "\n"
        + _draft_section(repo_root, run_dir)
        + "\n"
        + _review_section(repo_root, run_dir)
        + "\n"
        + _voice_rules_section(repo_root, run_dir)
        + "\n"
        + _AFTER_YOU
        + "\n"
        + _HYGIENE
    )


FACTCHECK_SCHEMA = (
    '{"verdict": "supported"|"unsupported", "claims": [{"claim", "source_id", '
    '"supported": <bool>, "reason"}]}'
)
SOURCE_QUALITY_SCHEMA = (
    '{"verdict": "sound"|"unsound", "claims": [{"source_id", "primary": <bool>, '
    '"authoritative": <bool>, "corroborated": <bool>, "note": "..."}], "reason": "..."}'
)
EDITORIAL_SCHEMA = (
    '{"verdict": "publishable"|"thin", "issues": [{"dimension": '
    '"non_obviousness"|"angle"|"structure", "note": "..."}], "reason": "..."}'
)


def build_evidence_judge_prompt(*, run_dir: Path, evidence_path: Path) -> str:
    """The evidence judge: fact-check per language + source quality, from one payload.

    ``evidence_path`` is the engine-built file holding, per language, the
    ``{claim, source_id}`` pairs and, per source, its label, url, excerpt and date. The
    judge never sees the drafts' prose.
    """
    p = _draft_paths(Path(run_dir))
    return (
        "You are the evidence judge for a personal engineering blog. You judge claims you\n"
        "did not write, and gates read your verdicts: nobody edits them afterwards.\n"
        "\n"
        "READ ONLY this file:\n"
        f"  - {evidence_path}\n"
        "It lists the cited sources (label, url, date, captured excerpt) and, per language\n"
        "(fr, en), the claims each paired with the source_id it cites. Open nothing else,\n"
        "and do not search the web: you judge the captured text.\n"
        "\n"
        "JUDGMENT 1 -- FACT-CHECK, once per language. For EACH claim decide whether the\n"
        "cited source's EXCERPT supports the CLAIM, semantically and across languages (a\n"
        "French claim may rest on an English excerpt). supported is true only when the\n"
        "excerpt carries the claim's figures, its attribution and its scope; a claim that\n"
        "adds a number, a date, a 'first' or an extent the excerpt does not state is\n"
        "unsupported. Give a one-line reason. Write, with the Write tool:\n"
        f"  {p['factcheck_fr']}\n"
        f"  {p['factcheck_en']}\n"
        f"each shaped {FACTCHECK_SCHEMA}\n"
        'where verdict is "unsupported" if and only if ANY claim is supported: false.\n'
        "\n"
        "JUDGMENT 2 -- SOURCE QUALITY, once for the whole source set. Fact-check asks\n"
        "whether an excerpt supports a claim; this asks whether the SOURCE is right to\n"
        "rest on. For each cited source_id assess: primary vs secondary; the authority of\n"
        "its origin; and whether the claims resting on it have INDEPENDENT corroboration\n"
        "among the OTHER cited sources. Write:\n"
        f"  {p['source_quality']}\n"
        f"shaped {SOURCE_QUALITY_SCHEMA}\n"
        'The verdict is "unsound" if and only if a load-bearing claim rests on a\n'
        "non-authoritative, confidently-wrong or single-origin source with no\n"
        'corroboration; otherwise "sound". The booleans are descriptive: a sound secondary\n'
        "source (primary false, authoritative true, corroborated true) is sound.\n"
        "\n"
        "Write those three files and no other. Use no emojis.\n"
    )


def build_editorial_judge_prompt(*, run_dir: Path) -> str:
    """The editorial judge: the finished EN article, judged as an article."""
    from ..gate.judge import build_judge_prompt  # lazy: keep prompts import-light

    p = _draft_paths(Path(run_dir))
    mandate = (
        "The first path is the brief (use its angle and outline only); the second is the\n"
        "finished article in English, the canonical realization of the argument.\n"
        "- Judge the FINISHED ARTICLE AS AN ARTICLE: is it NON-OBVIOUS (it says something\n"
        "  a knowledgeable reader did not already hold), is its ANGLE sound, and does its\n"
        "  STRUCTURE earn its length?\n"
        '- The verdict is "thin" if the angle is obvious, the structure is incoherent, or\n'
        '  the piece does not earn its length; otherwise "publishable". List each\n'
        "  shortcoming in issues with its dimension.\n"
        "- Do not re-argue whether the thesis is true (an earlier judge did), and do not\n"
        "  check facts or citations (another judge does).\n"
    )
    return build_judge_prompt(
        role="editorial judge",
        reads=(p["brief"], p["draft_en"]),
        out_path=p["editorial"],
        verdict_schema=EDITORIAL_SCHEMA,
        mandate=mandate,
    )


def build_revise_prompt(*, repo_root: Path, run_dir: Path, gate_reports: str) -> str:
    """A fresh author session that fixes what a report names, in both languages.

    ``gate_reports`` is either the failing gates' output or, on a draft that passes,
    the reader judges' remaining notes.
    """
    repo_root = Path(repo_root)
    run_dir = Path(run_dir)
    p = _draft_paths(run_dir)
    house_style = repo_root / "pipeline" / "house_style.md"
    return (
        "STAGE: Revise this bilingual article from the report in section 2.\n"
        "\n"
        f"You run INSIDE the repo at repo_root: {repo_root}\n"
        "\n"
        "1. READ the drafts, the claim->source map, the brief and the house style:\n"
        f"     {p['draft_fr']}\n"
        f"     {p['draft_en']}\n"
        f"     {p['csm']}\n"
        f"     {p['brief']}\n"
        f"     {house_style}\n"
        "   and the findings files the failing gates name (style-fr.json, style-en.json,\n"
        "   factcheck-fr.json, factcheck-en.json, source_quality.json, editorial.json), in:\n"
        f"     {p['draft_fr'].parent}\n"
        "\n"
        "2. THE REPORT (gates that failed, or the reader judges' notes):\n"
        f"{gate_reports.rstrip()}\n"
        "\n"
        "3. FIX what it reports, and nothing else:\n"
        "   - A reader-judge flag: rewrite the flagged passage the way the author would\n"
        "     say it to a colleague. Each suggested_fix describes what to change; the\n"
        "     wording is yours. When a passage only pads, delete it.\n"
        "   - An unsupported claim: reword it to what its excerpt states, re-source it to\n"
        "     a captured excerpt that does support it, or cut it. Never fabricate support\n"
        "     and never edit a captured excerpt.\n"
        "   - A source-quality or editorial finding: cut or re-ground the weak claim;\n"
        "     sharpen the angle or the structure the judge found thin.\n"
        "   - A deterministic gate: fix exactly what it prints.\n"
        "   Keep every other fact, number and citation. FR and EN stay parallel: a change\n"
        "   to the argument, a number or a cited [sN] lands in BOTH drafts, and the\n"
        "   claim->source map follows the drafts (same source_ids, both languages).\n"
        "   Never edit a findings file: fresh judges re-read your revision.\n"
        "\n"
        + _review_section(repo_root, run_dir)
        + "\n"
        + _voice_rules_section(repo_root, run_dir)
        + "\n"
        + _HYGIENE
    )


__all__ = [
    "build_draft_prompt",
    "build_evidence_judge_prompt",
    "build_editorial_judge_prompt",
    "build_revise_prompt",
    "FACTCHECK_SCHEMA",
    "SOURCE_QUALITY_SCHEMA",
    "EDITORIAL_SCHEMA",
]
