"""Markdown and JSON renderers for search bundles and the design catalogue."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from .designs import DESIGN_KEYS, DESIGNS, standards_for
from .prisma import render_prisma_markdown
from .validate import ValidationResult

if TYPE_CHECKING:  # pragma: no cover
    from .queries import SearchBundle


def render_bundle_json(bundle: "SearchBundle") -> str:
    return json.dumps(bundle.as_dict(), ensure_ascii=False, indent=2) + "\n"


def _concept_table(bundle: "SearchBundle") -> list[str]:
    labels = {
        "population": "P / population",
        "intervention": "I / intervention",
        "comparator": "C / comparator",
        "outcome": "O / outcome",
    }
    lines = ["| Element | Boolean group |", "| --- | --- |"]
    for key, clause in bundle.concepts.items():
        label = labels.get(key, key)
        value = clause.replace("|", "\\|")
        lines.append(f"| {label} | `{value}` |")
    return lines


def render_bundle_markdown(bundle: "SearchBundle") -> str:
    lines = [
        f"# {bundle.design.name_en} search",
        "",
        f"**Design key:** `{bundle.design.key}` · **Scope:** `{bundle.scope}` · "
        f"**Reporting standard:** {', '.join(bundle.design.standards)}",
        "",
        f"{bundle.design.note_en}",
        "",
        "## Concept blocks",
        "",
    ]
    lines.extend(_concept_table(bundle))
    lines.extend(
        [
            "",
            "## PubMed",
            "",
            "```text",
            bundle.pubmed_query,
            "```",
            "",
            f"[Run in PubMed]({bundle.pubmed_url})",
            "",
            "## Europe PMC",
            "",
            "```text",
            bundle.europepmc_query,
            "```",
            "",
            f"[Run in Europe PMC]({bundle.europepmc_url})",
            "",
            "## OpenAlex",
            "",
            "```text",
            bundle.openalex_url,
            "```",
            "",
            "## Canonical MeSH pages",
            "",
            f"- Browse the matrix: <{bundle.mesh_url}>",
            f"- Query the API: <{bundle.api_url}>",
            "",
            render_prisma_markdown(bundle),
            "---",
            "",
            bundle.as_dict()["disclaimer"],
            "",
        ]
    )
    return "\n".join(lines)


def render_designs_json() -> str:
    payload = {
        "schema": "pubmed-query-designs/v1",
        "designs": [DESIGNS[key].as_dict() for key in DESIGN_KEYS],
        "standards": {
            standard.key: standard.as_dict()
            for design in DESIGNS.values()
            for standard in standards_for(design)
        },
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def render_designs_markdown() -> str:
    lines = [
        "# Clinical study designs",
        "",
        "| Design | 中文 | Reporting standard | Broad filter | Narrow filter |",
        "| --- | --- | --- | --- | --- |",
    ]
    for key in DESIGN_KEYS:
        design = DESIGNS[key]
        lines.append(
            f"| `{key}` | {design.name_zh} | {', '.join(design.standards)} | "
            f"`{design.pubmed_broad}` | `{design.pubmed_narrow}` |"
        )
    lines.extend(
        [
            "",
            "## Reporting standards",
            "",
            "| Key | Name | Items |",
            "| --- | --- | --- |",
        ]
    )
    seen: set[str] = set()
    for design in DESIGNS.values():
        for standard in standards_for(design):
            if standard.key in seen:
                continue
            seen.add(standard.key)
            lines.append(f"| `{standard.key}` | {standard.name_en} | {standard.items} |")
    lines.extend(
        [
            "",
            "`broad` favours sensitivity; `narrow` favours specificity. Both are "
            "NLM Clinical Queries style presets, not official NLM filters.",
            "",
        ]
    )
    return "\n".join(lines)


def render_validation_markdown(result: ValidationResult) -> str:
    status = "VALID" if result.ok else "INVALID"
    lines = [f"# Query validation: {status}", ""]
    if result.errors:
        lines.extend(["## Errors", ""])
        for issue in result.errors:
            lines.append(f"- `{issue.code}` at {issue.position}: {issue.message}")
        lines.append("")
    if result.warnings:
        lines.extend(["## Warnings", ""])
        for issue in result.warnings:
            lines.append(f"- `{issue.code}` at {issue.position}: {issue.message}")
        lines.append("")
    if result.ok and not result.warnings:
        lines.append("No problems found.")
        lines.append("")
    return "\n".join(lines)


def render_validation_json(result: ValidationResult) -> str:
    return json.dumps(result.as_dict(), ensure_ascii=False, indent=2) + "\n"
