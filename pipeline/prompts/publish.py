"""Prompt builder for the PUBLISH stage's one judgment: concept extraction.

The engine publishes by itself (``pipeline.stages.publish publish`` projects both drafts
and writes both languages or neither, appends topic memory, emits the manifest) and
commits by itself. What needs a model is deciding which AI concepts the article teaches
and writing the definition of a new one; ``build_concepts_prompt`` is that session.

Pure function; paths ABSOLUTE; ASCII-only (no emoji, D-007).
"""
from __future__ import annotations

from pathlib import Path


def build_concepts_prompt(
    *, repo_root: Path, run_dir: Path, translation_key: str, article_path: Path
) -> str:
    """The concept-extraction session for the article just published."""
    repo_root = Path(repo_root)
    run_dir = Path(run_dir)
    concepts_base = f"PYTHONPATH={repo_root} python3 -m pipeline.stages.concepts"
    concepts_validate_cmd = f"{concepts_base} validate --repo-root {repo_root}"
    return (
        "STAGE: Concept extraction for the knowledge graph.\n"
        "\n"
        f"You run with cwd = the run dir, INSIDE the repo at repo_root: {repo_root}\n"
        "\n"
        "An article was just published. Fold it into the canonical concept store the\n"
        "graph page renders from.\n"
        f"   - the article (English): {article_path}\n"
        f"   - its translationKey: {translation_key}\n"
        "\n"
        "   - SEE what already exists (REUSE aggressively; an alias counts as the same\n"
        "     concept; never create a near-duplicate):\n"
        f"       {concepts_base} list --repo-root {repo_root}\n"
        "   - IDENTIFY the 3-8 AI concepts the published article genuinely teaches or\n"
        "     leans on (named techniques, mechanisms, architectures, practices -- not\n"
        "     every noun; a reader should learn about that concept by reading this\n"
        "     article).\n"
        "   - For each concept ALREADY in the store, cite the article on it (idempotent;\n"
        "     <translationKey> is the published article's translationKey):\n"
        f"       {concepts_base} link --repo-root {repo_root} --id <concept-id>"
        " --article <translationKey>\n"
        "   - For each GENUINELY NEW concept, write a JSON record and add it:\n"
        '       {"id": "<kebab-slug>", "label": {"fr": "...", "en": "..."},\n'
        '        "definition": {"fr": "...", "en": "..."}, "theme": "<one of:\n'
        "        agentic-ai | ml-fundamentals | infra-tooling | evals-quality>\",\n"
        '        "aliases": [...], "related": ["<existing concept ids>"],\n'
        '        "articles": ["<translationKey>"]}\n'
        "     Definitions: 1-2 sentences per language, self-contained, factual, written\n"
        "     for a practitioner; FR is idiomatic French (accents mandatory), not a\n"
        "     calque; NO em-dashes, NO emoji. The definition is CANONICAL and WRITE-ONCE:\n"
        "     the store refuses to overwrite it on later runs, so write it to stand for\n"
        "     years. Save the record to plans/task-publish/concept-<id>.json, then:\n"
        f"       {concepts_base} add --repo-root {repo_root}"
        " --file plans/task-publish/concept-<id>.json\n"
        "   - VALIDATE the store before finishing:\n"
        f"       {concepts_validate_cmd}\n"
        "\n"
        "Change nothing but the concept store and the concept-<id>.json files: the article\n"
        "is published, and the engine commits. Do not run git, pnpm or wrangler.\n"
    )


__all__ = ["build_concepts_prompt"]
