from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401

from pubmed_queries_cli.designs import (  # noqa: E402
    DESIGN_KEYS,
    DESIGNS,
    SCOPES,
    STANDARDS,
    get_design,
    standards_for,
)
from pubmed_queries_cli.validate import validate_query  # noqa: E402

EXPECTED = (
    "rct",
    "meta-analysis",
    "systematic-review",
    "cohort",
    "case-control",
    "cross-sectional",
    "diagnostic",
    "survival",
    "prediction-model",
    "case-report",
)


class DesignCatalogueTest(unittest.TestCase):
    def test_exactly_ten_designs_in_order(self) -> None:
        self.assertEqual(DESIGN_KEYS, EXPECTED)
        self.assertEqual(len(DESIGNS), 10)

    def test_two_scopes(self) -> None:
        self.assertEqual(SCOPES, ("broad", "narrow"))

    def test_every_design_has_reporting_standards(self) -> None:
        for key, design in DESIGNS.items():
            with self.subTest(design=key):
                self.assertTrue(design.standards)
                self.assertTrue(set(design.standards).issubset(STANDARDS))
                self.assertEqual(
                    tuple(standard.key for standard in standards_for(design)),
                    design.standards,
                )

    def test_reporting_standards_cover_all_guidelines(self) -> None:
        used = {key for design in DESIGNS.values() for key in design.standards}
        self.assertEqual(
            used,
            {"CONSORT", "PRISMA", "PRISMA-P", "STROBE", "STARD", "TRIPOD", "CARE"},
        )

    def test_broad_and_narrow_filters_differ(self) -> None:
        for key, design in DESIGNS.items():
            with self.subTest(design=key):
                self.assertNotEqual(design.pubmed_broad, design.pubmed_narrow)
                self.assertNotEqual(design.europepmc_broad, design.europepmc_narrow)
                self.assertGreaterEqual(len(design.pubmed_broad), len(design.pubmed_narrow))

    def test_broad_filter_has_more_or_equal_atoms(self) -> None:
        for key, design in DESIGNS.items():
            with self.subTest(design=key):
                self.assertGreaterEqual(
                    design.pubmed_broad.count(" OR "), design.pubmed_narrow.count(" OR ")
                )

    def test_filters_are_valid_pubmed_fragments(self) -> None:
        for key, design in DESIGNS.items():
            for scope in SCOPES:
                with self.subTest(design=key, scope=scope):
                    self.assertTrue(validate_query(design.pubmed(scope)).ok)

    def test_bilingual_names_are_present(self) -> None:
        for key, design in DESIGNS.items():
            with self.subTest(design=key):
                self.assertTrue(design.name_zh.strip())
                self.assertTrue(design.name_en.strip())
                self.assertTrue(design.family_zh.strip())
                self.assertTrue(design.family_en.strip())

    def test_case_report_maps_to_care(self) -> None:
        self.assertEqual(DESIGNS["case-report"].standards, ("CARE",))
        self.assertEqual(STANDARDS["CARE"].items, 13)

    def test_systematic_review_maps_to_prisma(self) -> None:
        design = DESIGNS["systematic-review"]
        self.assertIn("PRISMA", design.standards)
        self.assertIn("PRISMA-P", design.standards)

    def test_openalex_types_are_non_empty(self) -> None:
        for key, design in DESIGNS.items():
            with self.subTest(design=key):
                self.assertTrue(design.openalex_types)
                for value in design.openalex_types:
                    self.assertRegex(value, r"^[a-z-]+$")

    def test_as_dict_shape(self) -> None:
        payload = DESIGNS["rct"].as_dict()
        self.assertEqual(payload["key"], "rct")
        self.assertIn("broad", payload["pubmed"])
        self.assertIn("narrow", payload["pubmed"])
        self.assertEqual(payload["standards"], ["CONSORT"])

    def test_unknown_design_raises_with_choices(self) -> None:
        with self.assertRaises(KeyError) as ctx:
            get_design("umbrella-review")
        self.assertIn("systematic-review", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
