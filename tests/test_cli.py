from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401

from pubmed_queries_cli import __version__  # noqa: E402
from pubmed_queries_cli.cli import EXIT_INVALID, EXIT_OK, main  # noqa: E402

DATE = "2026-12-12"


def run(args: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(args)
    return code, out.getvalue(), err.getvalue()


class CliBuildTest(unittest.TestCase):
    def test_build_markdown(self) -> None:
        code, out, _ = run(
            [
                "build",
                "--design",
                "rct",
                "--mesh",
                "Atrial Fibrillation",
                "--synonyms",
                "AFib,AF",
                "--date",
                DATE,
            ]
        )
        self.assertEqual(code, EXIT_OK)
        self.assertIn("# Randomised controlled trial search", out)
        self.assertIn("## PRISMA-S search record", out)
        self.assertIn("https://global.jikeyan.cn/en/mesh/", out)

    def test_build_json(self) -> None:
        code, out, _ = run(
            [
                "build",
                "--design",
                "systematic-review",
                "--mesh",
                "Sepsis",
                "--years",
                "2020:2026",
                "--humans-only",
                "--oa-only",
                "--lang",
                "en",
                "--json",
                "--date",
                DATE,
            ]
        )
        self.assertEqual(code, EXIT_OK)
        payload = json.loads(out)
        self.assertEqual(payload["schema"], "pubmed-query/v1")
        self.assertEqual(payload["design"]["key"], "systematic-review")
        self.assertEqual(payload["filters"]["years"], ["2020", "2026"])
        self.assertTrue(payload["filters"]["humans_only"])
        self.assertIn("pmc[filter]", payload["pubmed"]["query"])
        self.assertIn("api/v1/mesh/search?q=", payload["links"]["api"])

    def test_build_bad_years_returns_one(self) -> None:
        code, out, err = run(
            [
                "build",
                "--design",
                "rct",
                "--mesh",
                "Sepsis",
                "--years",
                "2026:2020",
                "--date",
                DATE,
            ]
        )
        self.assertEqual(code, EXIT_INVALID)
        self.assertEqual(out, "")
        self.assertIn("first year", err)

    def test_build_writes_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "query.md"
            code, _, _ = run(
                [
                    "build",
                    "--design",
                    "cohort",
                    "--mesh",
                    "Sepsis",
                    "--md",
                    "--out",
                    str(target),
                    "--date",
                    DATE,
                ]
            )
            self.assertEqual(code, EXIT_OK)
            self.assertIn("# Cohort study search", target.read_text(encoding="utf-8"))


class CliPicoTest(unittest.TestCase):
    def test_pico_json(self) -> None:
        code, out, _ = run(
            [
                "pico",
                "--design",
                "diagnostic",
                "--p",
                "adults|elderly",
                "--i",
                "index test",
                "--c",
                "reference standard",
                "--o",
                "diagnosis",
                "--json",
                "--date",
                DATE,
            ]
        )
        self.assertEqual(code, EXIT_OK)
        payload = json.loads(out)
        self.assertEqual(
            list(payload["concepts"]),
            ["population", "intervention", "comparator", "outcome"],
        )
        self.assertIn('"elderly"[tiab]', payload["pubmed"]["query"])

    def test_pico_markdown(self) -> None:
        code, out, _ = run(
            [
                "pico",
                "--design",
                "rct",
                "--p",
                "adults",
                "--i",
                "exercise",
                "--date",
                DATE,
            ]
        )
        self.assertEqual(code, EXIT_OK)
        self.assertIn("## PubMed", out)


class CliDesignsTest(unittest.TestCase):
    def test_designs_json_lists_ten(self) -> None:
        code, out, _ = run(["designs", "--json"])
        self.assertEqual(code, EXIT_OK)
        payload = json.loads(out)
        self.assertEqual(len(payload["designs"]), 10)
        keys = [item["key"] for item in payload["designs"]]
        self.assertEqual(keys[-2:], ["prediction-model", "case-report"])

    def test_designs_markdown(self) -> None:
        code, out, _ = run(["designs"])
        self.assertEqual(code, EXIT_OK)
        self.assertIn("| `rct` | 随机对照试验 | CONSORT |", out)
        self.assertIn("CARE", out)


class CliValidateTest(unittest.TestCase):
    def test_valid_query_exit_zero(self) -> None:
        code, out, _ = run(["validate", '("Sepsis"[MeSH Terms]) AND (cohort[tiab])'])
        self.assertEqual(code, EXIT_OK)
        self.assertIn("VALID", out)

    def test_invalid_query_exit_one(self) -> None:
        code, out, _ = run(["validate", "heart and lung"])
        self.assertEqual(code, EXIT_INVALID)
        self.assertIn("INVALID", out)
        self.assertIn("lowercase_operator", out)

    def test_validate_json(self) -> None:
        code, out, _ = run(["validate", "heart AND lung", "--json"])
        self.assertEqual(code, EXIT_OK)
        payload = json.loads(out)
        self.assertTrue(payload["valid"])
        self.assertEqual(payload["errors"], [])


class CliMetaTest(unittest.TestCase):
    def test_version(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                main(["--version"])
        self.assertEqual(ctx.exception.code, 0)
        self.assertIn(__version__, out.getvalue())

    def test_unknown_design_is_usage_error(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            with contextlib.redirect_stderr(io.StringIO()):
                main(["build", "--design", "umbrella", "--mesh", "Sepsis"])
        self.assertEqual(ctx.exception.code, 2)

    def test_missing_command_is_usage_error(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            with contextlib.redirect_stderr(io.StringIO()):
                main([])
        self.assertEqual(ctx.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
