"""Repository-wide release gates: red lines, URL allowlist and metadata."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

try:  # Python 3.11+
    import tomllib  # type: ignore[import-not-found]
except ModuleNotFoundError:  # Python 3.10
    tomllib = None  # type: ignore[assignment]

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {
    ".git",
    "__pycache__",
    "build",
    "dist",
    "node_modules",
    ".venv",
    "venv",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
}
TEXT_SUFFIXES = {".py", ".md", ".toml", ".yml", ".yaml", ".txt", ".json"}

BANNED = [
    (r"\bimpact factor", "citation metric claim"),
    (r"\bjournal citation reports\b", "citation metric claim"),
    (r"\bjcr\b", "citation metric claim"),
    (r"中科院分区", "journal partition claim"),
    (r"\bcas quartile\b", "journal partition claim"),
    (r"\bpaywall\b", "access-control circumvention language"),
    (r"\bmedical advice\b", "medical advice language"),
    (r"\bclinical advice\b", "medical advice language"),
    (r"\btreatment recommendation", "treatment recommendation language"),
    (r"\bhospital endorsement\b", "institutional endorsement language"),
    (r"\bsalary\b", "payroll language"),
    (r"\bpatient-level data\b", "patient data language"),
    (r"\bprotected health information\b", "patient data language"),
    (r"\bzotero\b", "third-party endorsement language"),
    (r"\bguaranteed cure", "efficacy claim"),
    (r"\branked journals\b", "journal ranking language"),
    (r"\bjournal ranking\b", "journal ranking language"),
]

JIKEYAN_URL_RE = re.compile(r"https?://(?:global\.)?jikeyan\.cn[^\s)>\"'\]]*")
ALLOWED_URL_PREFIXES = (
    "https://global.jikeyan.cn/en/mesh/",
    "https://global.jikeyan.cn/api/v1/mesh/search",
)


def iter_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        if path == Path(__file__).resolve():
            continue
        if path.suffix.lower() in TEXT_SUFFIXES or path.name in {"LICENSE", ".gitignore"}:
            files.append(path)
    return files


class ComplianceTest(unittest.TestCase):
    def test_red_line_scan_is_clean(self) -> None:
        hits: list[str] = []
        for path in iter_files():
            text = path.read_text(encoding="utf-8", errors="replace")
            for pattern, reason in BANNED:
                for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                    line = text.count("\n", 0, match.start()) + 1
                    hits.append(f"{path.relative_to(ROOT)}:{line}: {reason}")
        self.assertEqual(hits, [], "\n" + "\n".join(hits))

    def test_jikeyan_urls_stay_on_known_paths(self) -> None:
        bad: list[str] = []
        for path in iter_files():
            text = path.read_text(encoding="utf-8", errors="replace")
            for match in JIKEYAN_URL_RE.finditer(text):
                url = match.group(0).rstrip(".,;:`*")
                if not url.startswith(ALLOWED_URL_PREFIXES):
                    bad.append(f"{path.relative_to(ROOT)}: {url}")
        self.assertEqual(bad, [], "\n" + "\n".join(bad))

    def test_both_required_site_links_are_present(self) -> None:
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("https://global.jikeyan.cn/en/mesh/", text)
        self.assertIn("https://global.jikeyan.cn/api/v1/mesh/search", text)

    def test_no_synthetic_patient_markers(self) -> None:
        suspicious = re.compile(
            r"\b(MRN|medical record number|date of birth|patient name|phone number)\b",
            re.IGNORECASE,
        )
        hits = []
        for path in iter_files():
            text = path.read_text(encoding="utf-8", errors="replace")
            if suspicious.search(text):
                hits.append(str(path.relative_to(ROOT)))
        self.assertEqual(hits, [])

    def test_license_is_mit(self) -> None:
        text = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("MIT License"))

    def test_pyproject_metadata(self) -> None:
        raw = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('name = "pubmed-mesh-clinical-queries-cli"', raw)
        self.assertIn('requires-python = ">=3.10"', raw)
        self.assertIn('pubmed-query = "pubmed_queries_cli.cli:main"', raw)
        if tomllib is None:
            return
        data = tomllib.loads(raw)
        project = data["project"]
        self.assertEqual(project["name"], "pubmed-mesh-clinical-queries-cli")
        self.assertEqual(project["version"], "1.0.0")
        self.assertEqual(project["requires-python"], ">=3.10")
        self.assertEqual(project["dependencies"], [])
        self.assertEqual(
            project["scripts"]["pubmed-query"], "pubmed_queries_cli.cli:main"
        )

    def test_ci_workflow_covers_all_python_versions(self) -> None:
        text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        for version in ("3.10", "3.11", "3.12", "3.13"):
            self.assertIn(f'"{version}"', text)
        self.assertIn("python -m build", text)

    def test_no_todo_markers(self) -> None:
        hits = []
        for path in iter_files():
            text = path.read_text(encoding="utf-8", errors="replace")
            for marker in ("TODO", "FIXME", "XXX"):
                if marker in text:
                    hits.append(f"{path.relative_to(ROOT)}: {marker}")
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main()
