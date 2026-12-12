from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401

from pubmed_queries_cli.validate import (  # noqa: E402
    ALLOWED_FIELDS,
    ValidationResult,
    format_issues,
    validate_query,
)

VALID = '("Atrial Fibrillation"[MeSH Terms]) AND ("randomized controlled trial"[tiab])'


def codes(result: ValidationResult) -> set[str]:
    return {issue.code for issue in result.issues}


class ValidateTest(unittest.TestCase):
    def test_valid_query(self) -> None:
        result = validate_query(VALID)
        self.assertTrue(result.ok)
        self.assertEqual(result.errors, [])

    def test_nested_parentheses(self) -> None:
        self.assertTrue(validate_query('(("a"[tiab]) OR ("b"[tiab]))').ok)

    def test_extra_closing_parenthesis(self) -> None:
        result = validate_query('("a"[tiab]))')
        self.assertFalse(result.ok)
        self.assertIn("unbalanced_parenthesis", codes(result))

    def test_missing_closing_parenthesis(self) -> None:
        result = validate_query('(("a"[tiab])')
        self.assertFalse(result.ok)
        self.assertIn("unbalanced_parenthesis", codes(result))

    def test_unclosed_quote(self) -> None:
        result = validate_query('"atrial fibrillation[tiab]')
        self.assertFalse(result.ok)
        self.assertIn("unclosed_quote", codes(result))

    def test_lowercase_and(self) -> None:
        result = validate_query("heart and lung")
        self.assertFalse(result.ok)
        self.assertIn("operator_case", codes(result))

    def test_mixed_case_operator(self) -> None:
        result = validate_query("heart And lung")
        self.assertFalse(result.ok)
        self.assertIn("operator_case", codes(result))

    def test_lowercase_or_and_not(self) -> None:
        for operator in ("or", "not"):
            with self.subTest(operator=operator):
                result = validate_query(f"heart {operator} lung")
                self.assertIn("operator_case", codes(result))

    def test_uppercase_operators_are_valid(self) -> None:
        self.assertTrue(validate_query("heart AND lung").ok)
        self.assertTrue(validate_query("heart OR lung").ok)
        self.assertTrue(validate_query("heart NOT lung").ok)

    def test_double_operator(self) -> None:
        result = validate_query("heart AND OR lung")
        self.assertIn("double_operator", codes(result))

    def test_dangling_operator(self) -> None:
        result = validate_query("heart AND")
        self.assertIn("dangling_operator", codes(result))

    def test_unknown_field(self) -> None:
        result = validate_query('heart[banana]')
        self.assertIn("unknown_field", codes(result))

    def test_empty_field(self) -> None:
        result = validate_query("heart[]")
        self.assertIn("empty_field", codes(result))

    def test_known_field_is_accepted(self) -> None:
        for field in ("tiab", "MeSH Terms", "dp", "la", "sb", "filter", "ptyp"):
            with self.subTest(field=field):
                self.assertIn(field.lower(), ALLOWED_FIELDS)
                self.assertTrue(validate_query(f'heart[{field}]').ok)

    def test_parentheses_inside_quotes_are_ignored(self) -> None:
        self.assertTrue(validate_query('"stroke (ischaemic)"[tiab]').ok)

    def test_brackets_inside_quotes_are_ignored(self) -> None:
        self.assertTrue(validate_query('"blood [venous]"[tiab]').ok)

    def test_unbalanced_brackets(self) -> None:
        result = validate_query("heart[tiab")
        self.assertIn("unbalanced_bracket", codes(result))

    def test_empty_query(self) -> None:
        result = validate_query("   ")
        self.assertFalse(result.ok)
        self.assertIn("empty_query", codes(result))

    def test_leading_not_is_a_warning(self) -> None:
        result = validate_query("NOT heart")
        self.assertTrue(result.ok)
        self.assertEqual([issue.code for issue in result.warnings], ["leading_not"])

    def test_as_dict(self) -> None:
        payload = validate_query("heart and lung").as_dict()
        self.assertFalse(payload["valid"])
        self.assertEqual(payload["errors"][0]["code"], "operator_case")

    def test_format_issues(self) -> None:
        text = format_issues(validate_query("heart and lung").issues)
        self.assertIn("operator_case", text)
        self.assertIn("ERROR", text)


if __name__ == "__main__":
    unittest.main()
