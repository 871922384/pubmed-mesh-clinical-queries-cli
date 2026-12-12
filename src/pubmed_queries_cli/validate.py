"""Static validation for PubMed query strings.

The checker is deliberately conservative: it catches the mistakes that make a
query fail silently or behave differently from the author's intent, without
pretending to be the PubMed parser.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable

ALLOWED_FIELDS: frozenset[str] = frozenset(
    {
        "ptyp",
        "pt",
        "tiab",
        "ti",
        "ab",
        "tw",
        "text words",
        "all fields",
        "mesh terms",
        "mesh",
        "mh",
        "majr",
        "sh",
        "au",
        "fa",
        "ta",
        "dp",
        "la",
        "sb",
        "filter",
        "uid",
        "pmid",
        "doi",
        "edat",
        "crdt",
        "pdat",
        "phs",
        "si",
        "ip",
        "volume",
        "issue",
        "pg",
        "aid",
        "isbn",
        "issn",
        "grants",
        "conflict",
        "publisher",
        "journal",
        "affiliation",
        "country",
        "subset",
    }
)

_TAG_RE = re.compile(r"\[([^\[\]]*)\]")
_OPERATOR_CASE_RE = re.compile(r"\b(and|or|not)\b", re.IGNORECASE)
_DOUBLE_OPERATOR_RE = re.compile(r"\b(?:AND|OR|NOT)\s+(?:AND|OR|NOT)\b")
_TRAILING_OPERATOR_RE = re.compile(r"\b(?:AND|OR|NOT)\s*$")
_LEADING_NOT_RE = re.compile(r"^\s*NOT\b")


@dataclass(frozen=True)
class Issue:
    code: str
    message: str
    position: int
    severity: str = "error"

    def as_dict(self) -> dict[str, object]:
        return {
            "code": self.code,
            "message": self.message,
            "position": self.position,
            "severity": self.severity,
        }


@dataclass
class ValidationResult:
    query: str
    issues: list[Issue] = field(default_factory=list)

    @property
    def errors(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == "error"]

    @property
    def warnings(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == "warning"]

    @property
    def ok(self) -> bool:
        return not self.errors

    def as_dict(self) -> dict[str, object]:
        return {
            "query": self.query,
            "valid": self.ok,
            "errors": [issue.as_dict() for issue in self.errors],
            "warnings": [issue.as_dict() for issue in self.warnings],
        }


def _mask_quoted(text: str, result: ValidationResult) -> str:
    """Replace quoted spans with spaces, recording an unclosed quote."""

    chars = list(text)
    in_quote = False
    quote_start = 0
    for index, char in enumerate(text):
        if char == '"':
            if in_quote:
                in_quote = False
            else:
                in_quote = True
                quote_start = index
            chars[index] = " "
        elif in_quote:
            chars[index] = " "
    if in_quote:
        result.issues.append(
            Issue(
                "unclosed_quote",
                "a double quote is never closed",
                quote_start + 1,
            )
        )
    return "".join(chars)


def _check_pairs(text: str, open_char: str, close_char: str, code: str, label: str, result: ValidationResult) -> None:
    stack: list[int] = []
    for index, char in enumerate(text):
        if char == open_char:
            stack.append(index)
        elif char == close_char:
            if not stack:
                result.issues.append(
                    Issue(code, f"unmatched closing {label}", index + 1)
                )
            else:
                stack.pop()
    for index in stack:
        result.issues.append(Issue(code, f"unmatched opening {label}", index + 1))


def validate_query(query: str) -> ValidationResult:
    """Validate parentheses, quotes, Boolean operator case and field tags."""

    result = ValidationResult(query=query)
    if not query or not query.strip():
        result.issues.append(Issue("empty_query", "the query is empty", 1))
        return result

    masked = _mask_quoted(query, result)
    _check_pairs(masked, "(", ")", "unbalanced_parenthesis", "parenthesis", result)
    _check_pairs(masked, "[", "]", "unbalanced_bracket", "bracket", result)

    for match in _TAG_RE.finditer(masked):
        raw = match.group(1)
        tag = " ".join(raw.split()).lower()
        if not tag:
            result.issues.append(Issue("empty_field", "empty field tag", match.start() + 1))
            continue
        if tag not in ALLOWED_FIELDS:
            result.issues.append(
                Issue(
                    "unknown_field",
                    f"unknown PubMed field tag [{raw.strip()}]",
                    match.start() + 1,
                )
            )

    for match in _OPERATOR_CASE_RE.finditer(masked):
        token = match.group(0)
        if token in {"AND", "OR", "NOT"}:
            continue
        result.issues.append(
            Issue(
                "operator_case",
                f"Boolean operator {token!r} must be uppercase",
                match.start() + 1,
            )
        )

    for match in _DOUBLE_OPERATOR_RE.finditer(masked):
        result.issues.append(
            Issue("double_operator", "two Boolean operators are adjacent", match.start() + 1)
        )

    trailing = _TRAILING_OPERATOR_RE.search(masked)
    if trailing:
        result.issues.append(
            Issue("dangling_operator", "the query ends with a Boolean operator", trailing.start() + 1)
        )

    leading = _LEADING_NOT_RE.search(masked)
    if leading:
        result.issues.append(
            Issue(
                "leading_not",
                "a query that starts with NOT returns an incomplete set",
                leading.start() + 1,
                severity="warning",
            )
        )

    return result


def format_issues(issues: Iterable[Issue]) -> str:
    lines = []
    for issue in issues:
        lines.append(
            f"{issue.severity.upper()} {issue.code} at {issue.position}: {issue.message}"
        )
    return "\n".join(lines)
