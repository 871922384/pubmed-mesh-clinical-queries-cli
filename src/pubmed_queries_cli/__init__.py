"""Zero-dependency PubMed / Europe PMC / OpenAlex query builder.

Public entry points live in :mod:`pubmed_queries_cli.queries`,
:mod:`pubmed_queries_cli.validate` and :mod:`pubmed_queries_cli.render`.
"""

from __future__ import annotations

from .designs import (
    DESIGN_KEYS,
    DESIGNS,
    SCOPES,
    STANDARDS,
    Design,
    ReportingStandard,
    get_design,
    standards_for,
)
from .queries import (
    DISCLAIMER,
    MESH_API_URL,
    MESH_BROWSE_URL,
    QueryBuildError,
    SearchBundle,
    build_filters,
    build_pico,
    build_search,
    concept_clause,
    escape_term,
    parse_years,
    split_synonyms,
)
from .validate import Issue, ValidationResult, validate_query

__version__ = "1.0.0"

__all__ = [
    "DESIGNS",
    "DESIGN_KEYS",
    "SCOPES",
    "STANDARDS",
    "Design",
    "ReportingStandard",
    "SearchBundle",
    "ValidationResult",
    "Issue",
    "QueryBuildError",
    "DISCLAIMER",
    "MESH_BROWSE_URL",
    "MESH_API_URL",
    "build_filters",
    "build_pico",
    "build_search",
    "concept_clause",
    "escape_term",
    "get_design",
    "parse_years",
    "split_synonyms",
    "standards_for",
    "validate_query",
    "__version__",
]
