from __future__ import annotations

import sys
import unittest
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401

from pubmed_queries_cli.designs import DESIGN_KEYS  # noqa: E402
from pubmed_queries_cli.queries import (  # noqa: E402
    OPENALEX_WORKS_URL,
    QueryBuildError,
    build_filters,
    build_search,
    concept_clause,
    escape_term,
    parse_years,
    split_synonyms,
)
from pubmed_queries_cli.validate import validate_query  # noqa: E402

DATE = "2026-12-12"


class TermHelpersTest(unittest.TestCase):
    def test_escape_removes_quotes_and_collapses_space(self) -> None:
        self.assertEqual(escape_term('  Atrial   "Fibrillation" '), "Atrial Fibrillation")

    def test_escape_rejects_empty(self) -> None:
        with self.assertRaises(QueryBuildError):
            escape_term('   ""  ')

    def test_split_synonyms_deduplicates(self) -> None:
        self.assertEqual(split_synonyms("AFib, AF, afib,AF"), ["AFib", "AF"])

    def test_split_synonyms_empty(self) -> None:
        self.assertEqual(split_synonyms(None), [])
        self.assertEqual(split_synonyms(" , "), [])

    def test_concept_clause_without_synonyms(self) -> None:
        self.assertEqual(concept_clause("Stroke"), '("Stroke"[tiab])')

    def test_concept_clause_with_synonyms(self) -> None:
        clause = concept_clause("Atrial Fibrillation", "MeSH Terms", ["AFib", "AF"])
        self.assertEqual(
            clause,
            '("Atrial Fibrillation"[MeSH Terms] OR "AFib"[tiab] OR "AF"[tiab])',
        )


class YearTest(unittest.TestCase):
    def test_range(self) -> None:
        self.assertEqual(parse_years("2020:2026"), ("2020", "2026"))

    def test_single_year(self) -> None:
        self.assertEqual(parse_years("2024"), ("2024", "2024"))

    def test_blank(self) -> None:
        self.assertIsNone(parse_years(None))
        self.assertIsNone(parse_years(" "))

    def test_reversed_range_rejected(self) -> None:
        with self.assertRaises(QueryBuildError):
            parse_years("2026:2020")

    def test_malformed_rejected(self) -> None:
        for value in ("20:26", "2020-2026", "abcd", "2020:"):
            with self.subTest(value=value):
                with self.assertRaises(QueryBuildError):
                    parse_years(value)


class BuildSearchTest(unittest.TestCase):
    def test_minimal_query(self) -> None:
        bundle = build_search(
            design="rct", mesh="Atrial Fibrillation", search_date=DATE
        )
        self.assertIn('("Atrial Fibrillation"[MeSH Terms])', bundle.pubmed_query)
        self.assertIn("Randomized Controlled Trial[ptyp]", bundle.pubmed_query)
        self.assertTrue(validate_query(bundle.pubmed_query).ok)

    def test_synonyms_are_ored(self) -> None:
        bundle = build_search(
            design="rct",
            mesh="Atrial Fibrillation",
            synonyms="AFib,AF",
            search_date=DATE,
        )
        self.assertIn('"AFib"[tiab] OR "AF"[tiab]', bundle.pubmed_query)

    def test_pico_concepts_are_anded(self) -> None:
        bundle = build_search(
            design="rct",
            mesh="Atrial Fibrillation",
            intervention="Apixaban",
            comparator="Warfarin",
            outcome="Stroke",
            search_date=DATE,
        )
        self.assertEqual(
            list(bundle.concepts),
            ["population", "intervention", "comparator", "outcome"],
        )
        self.assertEqual(bundle.pubmed_query.count(' AND ("'), 3)

    def test_narrow_uses_narrow_filter(self) -> None:
        broad = build_search(design="cohort", mesh="Sepsis", scope="broad", search_date=DATE)
        narrow = build_search(design="cohort", mesh="Sepsis", scope="narrow", search_date=DATE)
        self.assertIn('"cohort study"[tiab]', narrow.pubmed_query)
        self.assertNotEqual(broad.pubmed_query, narrow.pubmed_query)
        self.assertNotIn('"cohort study"[tiab]', broad.pubmed_query)

    def test_year_range_clause(self) -> None:
        bundle = build_search(
            design="rct", mesh="Sepsis", years="2020:2026", search_date=DATE
        )
        self.assertIn('("2020"[dp] : "2026"[dp])', bundle.pubmed_query)
        self.assertEqual(bundle.years, ("2020", "2026"))

    def test_single_year_clause(self) -> None:
        bundle = build_search(design="rct", mesh="Sepsis", years="2024", search_date=DATE)
        self.assertIn('("2024"[dp])', bundle.pubmed_query)

    def test_human_filter(self) -> None:
        bundle = build_search(
            design="cohort", mesh="Sepsis", humans_only=True, search_date=DATE
        )
        self.assertIn("Humans[MeSH Terms]", bundle.pubmed_query)
        self.assertTrue(bundle.humans_only)

    def test_open_access_filter(self) -> None:
        bundle = build_search(
            design="cohort", mesh="Sepsis", oa_only=True, search_date=DATE
        )
        self.assertIn("pmc[filter]", bundle.pubmed_query)
        self.assertIn("(OPEN_ACCESS:y)", bundle.europepmc_query)

    def test_language_filter(self) -> None:
        bundle = build_search(
            design="rct", mesh="Sepsis", lang="en", search_date=DATE
        )
        self.assertIn("english[la]", bundle.pubmed_query)
        self.assertIn('LANG:"eng"', bundle.europepmc_query)

    def test_all_designs_and_scopes_are_balanced(self) -> None:
        for design in DESIGN_KEYS:
            for scope in ("broad", "narrow"):
                with self.subTest(design=design, scope=scope):
                    bundle = build_search(
                        design=design,
                        mesh='Stroke (ischaemic) "acute"',
                        intervention="Thrombolysis",
                        outcome="Function",
                        scope=scope,
                        years="2015:2026",
                        humans_only=True,
                        oa_only=True,
                        lang="en",
                        search_date=DATE,
                    )
                    validation = validate_query(bundle.pubmed_query)
                    self.assertTrue(validation.ok, validation.as_dict())

    def test_quotes_in_mesh_term_are_neutralised(self) -> None:
        bundle = build_search(
            design="diagnostic",
            mesh='Test "with" quotes',
            search_date=DATE,
        )
        self.assertNotIn('""', bundle.pubmed_query)
        self.assertTrue(validate_query(bundle.pubmed_query).ok)

    def test_europepmc_query_shape(self) -> None:
        bundle = build_search(
            design="meta-analysis", mesh="Sepsis", scope="narrow", search_date=DATE
        )
        self.assertIn('PUB_TYPE:"Meta-Analysis"', bundle.europepmc_query)
        self.assertIn('(MESH:"Sepsis")', bundle.europepmc_query)
        self.assertNotIn("[MeSH Terms]", bundle.europepmc_query)

    def test_europepmc_synonyms_use_title_abs(self) -> None:
        bundle = build_search(
            design="rct",
            mesh="Atrial Fibrillation",
            synonyms="AFib,AF",
            intervention="Apixaban",
            search_date=DATE,
        )
        self.assertIn(
            '(MESH:"Atrial Fibrillation" OR TITLE_ABS:"AFib" OR TITLE_ABS:"AF")',
            bundle.europepmc_query,
        )
        self.assertIn('(TITLE_ABS:"Apixaban")', bundle.europepmc_query)

    def test_openalex_url_filters(self) -> None:
        bundle = build_search(
            design="systematic-review",
            mesh="Sepsis",
            intervention="Vitamin C",
            years="2020:2026",
            oa_only=True,
            lang="en",
            search_date=DATE,
        )
        decoded = urllib.parse.unquote_plus(bundle.openalex_url)
        self.assertTrue(decoded.startswith(OPENALEX_WORKS_URL))
        self.assertIn("type:review", decoded)
        self.assertIn("from_publication_date:2020-01-01", decoded)
        self.assertIn("to_publication_date:2026-12-31", decoded)
        self.assertIn("is_oa:true", decoded)
        self.assertIn("language:en", decoded)
        self.assertIn("search=Sepsis Vitamin C", decoded)

    def test_urls_are_encoded(self) -> None:
        bundle = build_search(design="rct", mesh="A&B", search_date=DATE)
        self.assertIn("A%26B", bundle.pubmed_url)
        self.assertNotIn(" ", bundle.pubmed_url)
        self.assertNotIn(" ", bundle.europepmc_url)

    def test_site_links(self) -> None:
        bundle = build_search(design="rct", mesh="Sepsis", search_date=DATE)
        self.assertEqual(bundle.mesh_url, "https://global.jikeyan.cn/en/mesh/")
        self.assertTrue(
            bundle.api_url.startswith("https://global.jikeyan.cn/api/v1/mesh/search?q=")
        )

    def test_empty_mesh_rejected(self) -> None:
        with self.assertRaises(QueryBuildError):
            build_search(design="rct", mesh='""', search_date=DATE)

    def test_unknown_design_rejected(self) -> None:
        with self.assertRaises(QueryBuildError):
            build_search(design="umbrella", mesh="Sepsis", search_date=DATE)

    def test_bad_scope_rejected(self) -> None:
        with self.assertRaises(QueryBuildError):
            build_search(design="rct", mesh="Sepsis", scope="wide", search_date=DATE)

    def test_bad_date_rejected(self) -> None:
        with self.assertRaises(QueryBuildError):
            build_search(design="rct", mesh="Sepsis", search_date="12/12/2026")

    def test_filters_helper(self) -> None:
        filters = build_filters(
            years=("2020", "2026"), humans_only=True, oa_only=True, lang="en"
        )
        self.assertEqual(len(filters["pubmed"]), 4)
        self.assertEqual(len(filters["europepmc"]), 3)


if __name__ == "__main__":
    unittest.main()
