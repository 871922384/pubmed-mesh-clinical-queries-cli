"""``pubmed-query`` command line interface."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from . import __version__
from .designs import DESIGN_KEYS
from .queries import QueryBuildError, build_pico, build_search
from .render import (
    render_bundle_json,
    render_bundle_markdown,
    render_designs_json,
    render_designs_markdown,
    render_validation_json,
    render_validation_markdown,
)
from .validate import validate_query

EXIT_OK = 0
EXIT_INVALID = 1
EXIT_USAGE = 2


def _add_output(parser: argparse.ArgumentParser) -> None:
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--json", action="store_true", help="emit JSON")
    group.add_argument("--md", action="store_true", help="emit Markdown (default)")
    parser.add_argument("--out", type=Path, help="write output to this file")


def _add_limits(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--scope",
        choices=("broad", "narrow"),
        default="broad",
        help="filter sensitivity preset (default: broad)",
    )
    parser.add_argument("--years", help="publication window, YYYY or YYYY:YYYY")
    parser.add_argument("--humans-only", action="store_true", help="restrict to human studies")
    parser.add_argument("--oa-only", action="store_true", help="restrict to open-access full text")
    parser.add_argument("--lang", help="language code, for example en or zh")
    parser.add_argument(
        "--date",
        dest="search_date",
        help="search date in ISO format (default: today)",
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pubmed-query",
        description=(
            "Build balanced PubMed, Europe PMC and OpenAlex searches for ten "
            "clinical study designs, with a PRISMA-S search record."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build", help="build a search from one MeSH concept")
    build.add_argument("--design", required=True, choices=DESIGN_KEYS)
    build.add_argument("--mesh", required=True, help='MeSH term, for example "Atrial Fibrillation"')
    build.add_argument("--synonyms", help="comma-separated free-text synonyms")
    build.add_argument("--intervention", help="intervention or exposure")
    build.add_argument("--comparator", help="comparator or control")
    build.add_argument("--outcome", help="primary outcome")
    _add_limits(build)
    _add_output(build)

    pico = sub.add_parser("pico", help="combine PICO concepts with AND groups")
    pico.add_argument("--design", required=True, choices=DESIGN_KEYS)
    pico.add_argument("--p", required=True, dest="population", help="population; use | for synonyms")
    pico.add_argument("--i", required=True, dest="intervention", help="intervention; use | for synonyms")
    pico.add_argument("--c", dest="comparator", help="comparator")
    pico.add_argument("--o", dest="outcome", help="outcome")
    _add_limits(pico)
    _add_output(pico)

    designs = sub.add_parser("designs", help="list the ten designs and reporting standards")
    _add_output(designs)

    validate = sub.add_parser("validate", help="statically validate a PubMed query")
    validate.add_argument("query", help="the PubMed query string to check")
    _add_output(validate)
    return parser


def _emit(text: str, out: Path | None) -> None:
    if out is None:
        sys.stdout.write(text)
        if not text.endswith("\n"):
            sys.stdout.write("\n")
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")


def _wants_json(args: argparse.Namespace) -> bool:
    return bool(getattr(args, "json", False))


def _cmd_build(args: argparse.Namespace) -> int:
    try:
        bundle = build_search(
            design=args.design,
            mesh=args.mesh,
            synonyms=args.synonyms,
            intervention=args.intervention,
            comparator=args.comparator,
            outcome=args.outcome,
            scope=args.scope,
            years=args.years,
            humans_only=args.humans_only,
            oa_only=args.oa_only,
            lang=args.lang,
            search_date=args.search_date,
        )
    except QueryBuildError as exc:
        print(f"pubmed-query: {exc}", file=sys.stderr)
        return EXIT_INVALID
    text = render_bundle_json(bundle) if _wants_json(args) else render_bundle_markdown(bundle)
    _emit(text, args.out)
    return EXIT_OK


def _cmd_pico(args: argparse.Namespace) -> int:
    try:
        bundle = build_pico(
            design=args.design,
            population=args.population,
            intervention=args.intervention,
            comparator=args.comparator,
            outcome=args.outcome,
            scope=args.scope,
            years=args.years,
            humans_only=args.humans_only,
            oa_only=args.oa_only,
            lang=args.lang,
            search_date=args.search_date,
        )
    except QueryBuildError as exc:
        print(f"pubmed-query: {exc}", file=sys.stderr)
        return EXIT_INVALID
    text = render_bundle_json(bundle) if _wants_json(args) else render_bundle_markdown(bundle)
    _emit(text, args.out)
    return EXIT_OK


def _cmd_designs(args: argparse.Namespace) -> int:
    text = render_designs_json() if _wants_json(args) else render_designs_markdown()
    _emit(text, args.out)
    return EXIT_OK


def _cmd_validate(args: argparse.Namespace) -> int:
    result = validate_query(args.query)
    text = render_validation_json(result) if _wants_json(args) else render_validation_markdown(result)
    _emit(text, args.out)
    return EXIT_OK if result.ok else EXIT_INVALID


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "build":
        return _cmd_build(args)
    if args.command == "pico":
        return _cmd_pico(args)
    if args.command == "designs":
        return _cmd_designs(args)
    if args.command == "validate":
        return _cmd_validate(args)
    parser.error("unknown command")
    return EXIT_USAGE


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
