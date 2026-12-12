from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401

from pubmed_queries_cli.prisma import build_prisma_record, render_prisma_markdown  # noqa: E402
from pubmed_queries_cli.queries import build_search  # noqa: E402

DATE = "2026-12-12"


def bundle(**overrides: object):
    params = {
        "design": "rct",
        "mesh": "Atrial Fibrillation",
        "intervention": "Apixaban",
        "comparator": "Warfarin",
        "outcome": "Stroke",
        "years": "2020:2026",
        "humans_only": True,
        "oa_only": True,
        "lang": "en",
        "search_date": DATE,
    }
    params.update(overrides)
    return build_search(**params)  # type: ignore[arg-type]


class PrismaTest(unittest.TestCase):
    def test_record_has_core_elements(self) -> None:
        record = build_prisma_record(bundle())
        for key in (
            "search_date",
            "databases",
            "interface",
            "design",
            "scope",
            "pubmed_query",
            "europepmc_query",
            "openalex_url",
            "limits",
            "deduplication",
            "peer_review",
            "updates",
            "reproducibility",
        ):
            self.assertIn(key, record)

    def test_record_date_and_databases(self) -> None:
        record = build_prisma_record(bundle())
        self.assertEqual(record["search_date"], DATE)
        self.assertEqual(
            record["databases"], ["PubMed (NLM)", "Europe PMC", "OpenAlex"]
        )

    def test_limits_summary(self) -> None:
        record = build_prisma_record(bundle())
        self.assertEqual(
            record["limits"],
            "publication years 2020-2026; human participants; open-access full text; language en",
        )

    def test_no_limits(self) -> None:
        record = build_prisma_record(
            build_search(design="rct", mesh="Sepsis", search_date=DATE)
        )
        self.assertEqual(record["limits"], "none")

    def test_markdown_contains_table_and_queries(self) -> None:
        text = render_prisma_markdown(bundle())
        self.assertIn("## PRISMA-S search record", text)
        self.assertIn("| Element | Value |", text)
        self.assertIn("### PubMed query", text)
        self.assertIn("### Europe PMC query", text)
        self.assertIn("### OpenAlex URL", text)
        self.assertIn('("Atrial Fibrillation"[MeSH Terms])', text)

    def test_markdown_table_rows_are_well_formed(self) -> None:
        text = render_prisma_markdown(bundle())
        table_lines = [line for line in text.splitlines() if line.startswith("|")]
        self.assertGreaterEqual(len(table_lines), 14)
        for line in table_lines:
            self.assertTrue(line.endswith("|"))

    def test_scope_definition(self) -> None:
        broad = build_prisma_record(bundle(scope="broad"))
        narrow = build_prisma_record(bundle(scope="narrow"))
        self.assertIn("sensitivity", str(broad["scope_definition"]))
        self.assertIn("specificity", str(narrow["scope_definition"]))

    def test_reporting_standards_recorded(self) -> None:
        record = build_prisma_record(bundle(design="case-report", intervention=None))
        self.assertEqual(record["reporting_standards"], ["CARE"])


if __name__ == "__main__":
    unittest.main()
