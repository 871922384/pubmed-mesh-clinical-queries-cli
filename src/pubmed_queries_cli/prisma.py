"""Render a PRISMA-S style search record for a search bundle."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover - import cycle guard for type checkers
    from .queries import SearchBundle


def _limit_summary(bundle: "SearchBundle") -> str:
    parts: list[str] = []
    if bundle.years:
        start, end = bundle.years
        parts.append(f"publication years {start}-{end}")
    if bundle.humans_only:
        parts.append("human participants")
    if bundle.oa_only:
        parts.append("open-access full text")
    if bundle.lang:
        parts.append(f"language {bundle.lang}")
    return "; ".join(parts) if parts else "none"


def build_prisma_record(bundle: "SearchBundle") -> dict[str, object]:
    """Return a structured, reproducible search record."""

    return {
        "search_date": bundle.search_date,
        "databases": ["PubMed (NLM)", "Europe PMC", "OpenAlex"],
        "interface": "pubmed-query 1.0.0 (offline query builder)",
        "design": bundle.design.key,
        "design_name_en": bundle.design.name_en,
        "design_name_zh": bundle.design.name_zh,
        "reporting_standards": list(bundle.design.standards),
        "scope": bundle.scope,
        "scope_definition": (
            "broad = sensitivity-weighted NLM Clinical Queries style preset"
            if bundle.scope == "broad"
            else "narrow = specificity-weighted NLM Clinical Queries style preset"
        ),
        "pubmed_query": bundle.pubmed_query,
        "europepmc_query": bundle.europepmc_query,
        "openalex_url": bundle.openalex_url,
        "limits": _limit_summary(bundle),
        "deduplication": (
            "Deduplicate by DOI first, then PMID/PMCID, then normalised title and year; "
            "record the number removed at each step."
        ),
        "peer_review": (
            "Have a second reviewer check the concept blocks, field tags and limits "
            "before the search is run."
        ),
        "updates": (
            "Record the date of every re-run; do not overwrite an earlier search record."
        ),
        "reproducibility": (
            "Re-run the exact PubMed and Europe PMC strings plus the OpenAlex URL; "
            "the filters are listed separately so they can be removed deliberately."
        ),
        "notes": bundle.design.note_en,
    }


def render_prisma_markdown(bundle: "SearchBundle") -> str:
    """Render the record as a Markdown table with the full queries below it."""

    record = build_prisma_record(bundle)
    rows = [
        ("Search date", record["search_date"]),
        ("Databases", ", ".join(record["databases"])),
        ("Interface", record["interface"]),
        ("Design", f"{record['design']} - {record['design_name_en']}"),
        ("Reporting standard", ", ".join(record["reporting_standards"])),
        ("Scope", f"{record['scope']} ({record['scope_definition']})"),
        ("Limits and restrictions", record["limits"]),
        ("Deduplication", record["deduplication"]),
        ("Peer review", record["peer_review"]),
        ("Search updates", record["updates"]),
        ("Reproducibility", record["reproducibility"]),
        ("Design note", record["notes"]),
    ]
    lines = [
        "## PRISMA-S search record",
        "",
        "| Element | Value |",
        "| --- | --- |",
    ]
    for label, value in rows:
        clean = str(value).replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {label} | {clean} |")
    lines.extend(
        [
            "",
            "### PubMed query",
            "",
            "```text",
            str(record["pubmed_query"]),
            "```",
            "",
            "### Europe PMC query",
            "",
            "```text",
            str(record["europepmc_query"]),
            "```",
            "",
            "### OpenAlex URL",
            "",
            "```text",
            str(record["openalex_url"]),
            "```",
            "",
        ]
    )
    return "\n".join(lines)
