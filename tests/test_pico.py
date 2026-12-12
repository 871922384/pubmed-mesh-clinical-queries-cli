from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401

from pubmed_queries_cli.queries import QueryBuildError, build_pico  # noqa: E402
from pubmed_queries_cli.validate import validate_query  # noqa: E402

DATE = "2026-12-12"


class PicoTest(unittest.TestCase):
    def test_required_elements(self) -> None:
        meta = build_pico(
            design="rct",
            population="adults",
            intervention="exercise",
            search_date=DATE,
        )
        self.assertEqual(list(meta.concepts), ["population", "intervention"])
        self.assertIn('("adults"[tiab])', meta.pubmed_query)
        self.assertIn('("exercise"[tiab])', meta.pubmed_query)

    def test_full_pico(self) -> None:
        bundle = build_pico(
            design="cohort",
            population="adults",
            intervention="statin",
            comparator="placebo",
            outcome="myocardial infarction",
            search_date=DATE,
        )
        self.assertEqual(
            list(bundle.concepts),
            ["population", "intervention", "comparator", "outcome"],
        )
        self.assertIn('("myocardial infarction"[tiab])', bundle.pubmed_query)
        self.assertTrue(validate_query(bundle.pubmed_query).ok)

    def test_synonyms_with_pipe(self) -> None:
        bundle = build_pico(
            design="cohort",
            population="adults|elderly",
            intervention="exercise|physical activity",
            search_date=DATE,
        )
        self.assertIn('("adults"[tiab] OR "elderly"[tiab])', bundle.pubmed_query)
        self.assertIn(
            '("exercise"[tiab] OR "physical activity"[tiab])', bundle.pubmed_query
        )

    def test_quotes_and_parentheses_are_safe(self) -> None:
        bundle = build_pico(
            design="diagnostic",
            population='adults (18+) "hospitalised"',
            intervention="index test",
            search_date=DATE,
        )
        self.assertNotIn('""', bundle.pubmed_query)
        self.assertTrue(validate_query(bundle.pubmed_query).ok)

    def test_missing_population_rejected(self) -> None:
        with self.assertRaises(QueryBuildError):
            build_pico(design="rct", population=" ", intervention="drug", search_date=DATE)

    def test_missing_intervention_rejected(self) -> None:
        with self.assertRaises(QueryBuildError):
            build_pico(design="rct", population="adults", intervention="", search_date=DATE)

    def test_limits_apply_to_pico(self) -> None:
        bundle = build_pico(
            design="rct",
            population="adults",
            intervention="drug",
            years="2020:2026",
            humans_only=True,
            oa_only=True,
            lang="en",
            search_date=DATE,
        )
        self.assertIn('("2020"[dp] : "2026"[dp])', bundle.pubmed_query)
        self.assertIn("Humans[MeSH Terms]", bundle.pubmed_query)
        self.assertIn("pmc[filter]", bundle.pubmed_query)
        self.assertIn("english[la]", bundle.pubmed_query)


if __name__ == "__main__":
    unittest.main()
