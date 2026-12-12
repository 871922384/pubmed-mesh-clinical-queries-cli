"""Compose balanced PubMed, Europe PMC and OpenAlex searches.

All public builders return plain data structures; nothing here performs an
HTTP request, reads a file or depends on a third-party package.
"""

from __future__ import annotations

import datetime as _dt
import re
import urllib.parse
from dataclasses import dataclass
from typing import Iterable, Mapping, Sequence

from .designs import Design, get_design

MESH_BROWSE_URL = "https://global.jikeyan.cn/en/mesh/"
MESH_API_URL = "https://global.jikeyan.cn/api/v1/mesh/search"
PUBMED_SEARCH_URL = "https://pubmed.ncbi.nlm.nih.gov/"
EUROPEPMC_SEARCH_URL = "https://europepmc.org/search"
OPENALEX_WORKS_URL = "https://api.openalex.org/works"

_LANGUAGE_PUBMED = {
    "en": "english",
    "zh": "chinese",
    "fr": "french",
    "de": "german",
    "es": "spanish",
    "ja": "japanese",
    "pt": "portuguese",
    "ko": "korean",
    "it": "italian",
    "ru": "russian",
}

_LANGUAGE_EUROPEPMC = {
    "en": "eng",
    "zh": "chi",
    "fr": "fre",
    "de": "ger",
    "es": "spa",
    "ja": "jpn",
    "pt": "por",
    "ko": "kor",
    "it": "ita",
    "ru": "rus",
}

_YEARS_RE = re.compile(r"^(\d{4})(?::(\d{4}))?$")
_TERM_NOISE_RE = re.compile(r'["\u201c\u201d]')


class QueryBuildError(ValueError):
    """Raised when search input cannot produce a valid query."""


def escape_term(value: str) -> str:
    """Return a phrase that is safe inside double quotes.

    Quotation marks would terminate the phrase, so they are replaced by a
    space. Parentheses and brackets are kept because PubMed treats them
    literally inside a quoted phrase.
    """

    cleaned = _TERM_NOISE_RE.sub(" ", value or "")
    cleaned = " ".join(cleaned.split())
    if not cleaned:
        raise QueryBuildError("a search term must contain at least one visible character")
    return cleaned


def split_synonyms(value: str | None, separator: str = ",") -> list[str]:
    if not value:
        return []
    seen: set[str] = set()
    out: list[str] = []
    for part in value.split(separator):
        item = " ".join(part.split())
        if not item:
            continue
        key = item.casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(escape_term(item))
    return out


def concept_clause(term: str, field: str = "tiab", synonyms: Iterable[str] = ()) -> str:
    """Build one parenthesised OR group for a concept and its synonyms."""

    primary = escape_term(term)
    atoms = [f'"{primary}"[{field}]']
    seen = {primary.casefold()}
    for synonym in synonyms:
        cleaned = escape_term(synonym)
        if cleaned.casefold() in seen:
            continue
        seen.add(cleaned.casefold())
        atoms.append(f'"{cleaned}"[tiab]')
    return "(" + " OR ".join(atoms) + ")"


def europepmc_concept(
    term: str, synonyms: Iterable[str] = (), *, mesh: bool = False
) -> str:
    """Build a Europe PMC OR group with Europe PMC field names."""

    primary = escape_term(term)
    atoms = [f'MESH:"{primary}"' if mesh else f'TITLE_ABS:"{primary}"']
    seen = {primary.casefold()}
    for synonym in synonyms:
        cleaned = escape_term(synonym)
        if cleaned.casefold() in seen:
            continue
        seen.add(cleaned.casefold())
        atoms.append(f'TITLE_ABS:"{cleaned}"')
    return "(" + " OR ".join(atoms) + ")"


def parse_years(value: str | None) -> tuple[str, str] | None:
    if value is None or not str(value).strip():
        return None
    text = str(value).strip()
    match = _YEARS_RE.match(text)
    if not match:
        raise QueryBuildError("years must look like YYYY or YYYY:YYYY")
    start = match.group(1)
    end = match.group(2) or start
    start_year, end_year = int(start), int(end)
    if not (1800 <= start_year <= 2100 and 1800 <= end_year <= 2100):
        raise QueryBuildError("years must fall between 1800 and 2100")
    if start_year > end_year:
        raise QueryBuildError("the first year must not be later than the second year")
    return start, end


def _pubmed_year_clause(years: tuple[str, str] | None) -> str | None:
    if years is None:
        return None
    start, end = years
    if start == end:
        return f'("{start}"[dp])'
    return f'("{start}"[dp] : "{end}"[dp])'


def _europepmc_year_clause(years: tuple[str, str] | None) -> str | None:
    if years is None:
        return None
    start, end = years
    return f"(FIRST_PDATE:[{start}-01-01 TO {end}-12-31])"


def _pubmed_language_clause(lang: str | None) -> str | None:
    if not lang:
        return None
    name = _LANGUAGE_PUBMED.get(lang.lower(), lang.lower())
    return f"({name}[la])"


def _europepmc_language_clause(lang: str | None) -> str | None:
    if not lang:
        return None
    code = _LANGUAGE_EUROPEPMC.get(lang.lower(), lang.lower())
    return f'(LANG:"{code}")'


def build_filters(
    *,
    years: tuple[str, str] | None = None,
    humans_only: bool = False,
    oa_only: bool = False,
    lang: str | None = None,
) -> dict[str, list[str]]:
    """Return PubMed and Europe PMC limit clauses, each already parenthesised."""

    pubmed: list[str] = []
    europepmc: list[str] = []
    clauses = {
        "years": _pubmed_year_clause(years),
        "humans": "(Humans[MeSH Terms])" if humans_only else None,
        "open_access": '(pmc[filter] OR "free full text"[sb])' if oa_only else None,
        "language": _pubmed_language_clause(lang),
    }
    for clause in clauses.values():
        if clause:
            pubmed.append(clause)

    e_clauses = {
        "years": _europepmc_year_clause(years),
        "open_access": "(OPEN_ACCESS:y)" if oa_only else None,
        "language": _europepmc_language_clause(lang),
    }
    for clause in e_clauses.values():
        if clause:
            europepmc.append(clause)
    return {"pubmed": pubmed, "europepmc": europepmc}


@dataclass(frozen=True)
class SearchBundle:
    design: Design
    scope: str
    concepts: Mapping[str, str]
    pubmed_query: str
    europepmc_query: str
    openalex_url: str
    filters: Mapping[str, list[str]]
    search_date: str
    years: tuple[str, str] | None = None
    humans_only: bool = False
    oa_only: bool = False
    lang: str | None = None

    @property
    def pubmed_url(self) -> str:
        return PUBMED_SEARCH_URL + "?term=" + urllib.parse.quote(self.pubmed_query, safe="")

    @property
    def europepmc_url(self) -> str:
        return EUROPEPMC_SEARCH_URL + "?query=" + urllib.parse.quote(self.europepmc_query, safe="")

    @property
    def mesh_url(self) -> str:
        return MESH_BROWSE_URL

    @property
    def api_url(self) -> str:
        return MESH_API_URL + "?q=" + urllib.parse.quote(
            self.concepts.get("population", self.design.name_en), safe=""
        )

    def prisma_record(self) -> dict[str, object]:
        from .prisma import build_prisma_record

        return build_prisma_record(self)

    def as_dict(self) -> dict[str, object]:
        return {
            "schema": "pubmed-query/v1",
            "design": {
                "key": self.design.key,
                "name_zh": self.design.name_zh,
                "name_en": self.design.name_en,
                "standards": list(self.design.standards),
            },
            "scope": self.scope,
            "concepts": dict(self.concepts),
            "pubmed": {
                "query": self.pubmed_query,
                "url": self.pubmed_url,
                "filter": self.design.pubmed(self.scope),
            },
            "europepmc": {
                "query": self.europepmc_query,
                "url": self.europepmc_url,
                "filter": self.design.europepmc(self.scope),
            },
            "openalex": {"url": self.openalex_url},
            "filters": {
                "years": list(self.years) if self.years else None,
                "humans_only": self.humans_only,
                "oa_only": self.oa_only,
                "language": self.lang,
            },
            "links": {
                "mesh": self.mesh_url,
                "api": self.api_url,
            },
            "prisma_s": self.prisma_record(),
            "disclaimer": DISCLAIMER,
        }


DISCLAIMER = (
    "Literature-search and methods-teaching aid only. It does not provide "
    "diagnosis or treatment decisions, does not circumvent publisher access "
    "controls, and contains no citation metrics or patient records."
)


def _openalex_url(
    search_terms: Sequence[str],
    types: Sequence[str],
    years: tuple[str, str] | None,
    oa_only: bool,
    lang: str | None,
) -> str:
    filters: list[str] = []
    if types:
        filters.append("type:" + "|".join(types))
    if years:
        filters.append(f"from_publication_date:{years[0]}-01-01")
        filters.append(f"to_publication_date:{years[1]}-12-31")
    if oa_only:
        filters.append("is_oa:true")
    if lang:
        filters.append(f"language:{lang.lower()}")
    params: dict[str, str] = {
        "search": " ".join(t for t in search_terms if t),
        "per-page": "50",
    }
    if filters:
        params["filter"] = ",".join(filters)
    return OPENALEX_WORKS_URL + "?" + urllib.parse.urlencode(params)


def build_search(
    *,
    design: str,
    mesh: str,
    synonyms: str | Iterable[str] | None = None,
    intervention: str | None = None,
    comparator: str | None = None,
    outcome: str | None = None,
    scope: str = "broad",
    years: str | None = None,
    humans_only: bool = False,
    oa_only: bool = False,
    lang: str | None = None,
    search_date: str | None = None,
) -> SearchBundle:
    """Build the complete search bundle for one MeSH concept and design."""

    try:
        selected = get_design(design)
    except KeyError as exc:
        raise QueryBuildError(str(exc)) from exc
    if scope not in ("broad", "narrow"):
        raise QueryBuildError("scope must be broad or narrow")
    if isinstance(synonyms, str):
        synonym_list: list[str] = split_synonyms(synonyms)
    else:
        synonym_list = [escape_term(item) for item in (synonyms or [])]

    population = concept_clause(mesh, "MeSH Terms", synonym_list)
    epmc_population = europepmc_concept(mesh, synonym_list, mesh=True)
    concept_clauses: list[str] = [population]
    epmc_concept_clauses: list[str] = [epmc_population]
    concepts: dict[str, str] = {"population": population}
    if intervention:
        clause = concept_clause(intervention, "tiab")
        concept_clauses.append(clause)
        epmc_concept_clauses.append(europepmc_concept(intervention))
        concepts["intervention"] = clause
    if comparator:
        clause = concept_clause(comparator, "tiab")
        concept_clauses.append(clause)
        epmc_concept_clauses.append(europepmc_concept(comparator))
        concepts["comparator"] = clause
    if outcome:
        clause = concept_clause(outcome, "tiab")
        concept_clauses.append(clause)
        epmc_concept_clauses.append(europepmc_concept(outcome))
        concepts["outcome"] = clause

    parsed_years = parse_years(years)
    filters = build_filters(
        years=parsed_years,
        humans_only=humans_only,
        oa_only=oa_only,
        lang=lang,
    )

    pubmed_parts = list(concept_clauses)
    pubmed_parts.append("(" + selected.pubmed(scope) + ")")
    pubmed_parts.extend(filters["pubmed"])
    pubmed_query = " AND ".join(pubmed_parts)

    europepmc_parts = list(epmc_concept_clauses)
    europepmc_parts.append(selected.europepmc(scope))
    europepmc_parts.extend(filters["europepmc"])
    europepmc_query = " AND ".join(europepmc_parts)

    search_terms = [escape_term(mesh)]
    for value in (intervention, comparator, outcome):
        if value:
            search_terms.append(escape_term(value))
    openalex_url = _openalex_url(
        search_terms, selected.openalex_types, parsed_years, oa_only, lang
    )

    if search_date is None:
        search_date = _dt.date.today().isoformat()
    try:
        parsed_date = _dt.date.fromisoformat(search_date)
    except ValueError as exc:
        raise QueryBuildError("search_date must use ISO format YYYY-MM-DD") from exc

    return SearchBundle(
        design=selected,
        scope=scope,
        concepts=concepts,
        pubmed_query=pubmed_query,
        europepmc_query=europepmc_query,
        openalex_url=openalex_url,
        filters=filters,
        search_date=parsed_date.isoformat(),
        years=parsed_years,
        humans_only=humans_only,
        oa_only=oa_only,
        lang=lang,
    )


def build_pico(
    *,
    design: str,
    population: str,
    intervention: str,
    comparator: str | None = None,
    outcome: str | None = None,
    scope: str = "broad",
    years: str | None = None,
    humans_only: bool = False,
    oa_only: bool = False,
    lang: str | None = None,
    search_date: str | None = None,
) -> SearchBundle:
    """Build a PICO search where each P/I/C/O element is its own AND group.

    A vertical bar separates synonyms inside one element, for example
    ``"adults|elderly"``.
    """

    if not population.strip():
        raise QueryBuildError("P (population) is required")
    if not intervention.strip():
        raise QueryBuildError("I (intervention) is required")

    def clause(value: str) -> tuple[str, str]:
        parts = split_synonyms(value, "|")
        primary, rest = parts[0], parts[1:]
        return (
            concept_clause(primary, "tiab", rest),
            europepmc_concept(primary, rest),
        )

    pairs: list[tuple[str, str]] = [clause(population), clause(intervention)]
    names = ["population", "intervention"]
    if comparator:
        pairs.append(clause(comparator))
        names.append("comparator")
    if outcome:
        pairs.append(clause(outcome))
        names.append("outcome")
    concepts = [pair[0] for pair in pairs]
    epmc_concepts = [pair[1] for pair in pairs]

    try:
        selected = get_design(design)
    except KeyError as exc:
        raise QueryBuildError(str(exc)) from exc
    if scope not in ("broad", "narrow"):
        raise QueryBuildError("scope must be broad or narrow")

    parsed_years = parse_years(years)
    filters = build_filters(
        years=parsed_years,
        humans_only=humans_only,
        oa_only=oa_only,
        lang=lang,
    )
    pubmed_query = " AND ".join(
        concepts + ["(" + selected.pubmed(scope) + ")"] + filters["pubmed"]
    )
    europepmc_query = " AND ".join(
        epmc_concepts + [selected.europepmc(scope)] + filters["europepmc"]
    )
    search_terms = [escape_term(population), escape_term(intervention)]
    for value in (comparator, outcome):
        if value:
            search_terms.append(escape_term(value))
    openalex_url = _openalex_url(
        search_terms, selected.openalex_types, parsed_years, oa_only, lang
    )
    if search_date is None:
        search_date = _dt.date.today().isoformat()
    try:
        parsed_date = _dt.date.fromisoformat(search_date)
    except ValueError as exc:
        raise QueryBuildError("search_date must use ISO format YYYY-MM-DD") from exc

    return SearchBundle(
        design=selected,
        scope=scope,
        concepts=dict(zip(names, concepts)),
        pubmed_query=pubmed_query,
        europepmc_query=europepmc_query,
        openalex_url=openalex_url,
        filters=filters,
        search_date=parsed_date.isoformat(),
        years=parsed_years,
        humans_only=humans_only,
        oa_only=oa_only,
        lang=lang,
    )
