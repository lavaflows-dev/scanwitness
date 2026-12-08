"""Command-line interface for ScanWitness."""

from __future__ import annotations

import argparse
import json
import platform
import sys
from dataclasses import replace
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from .comparison import ScanWitnessComparator
from .config import ComparisonConfig
from .errors import ScanWitnessError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="scanwitness",
        description="Auditable point-cloud comparisons by Lavaflows.",
    )
    parser.add_argument("--version", action="version", version="ScanWitness 0.1.0-alpha")
    subparsers = parser.add_subparsers(dest="command", required=True)

    compare = subparsers.add_parser("compare", help="compare two point clouds")
    compare.add_argument("reference", type=Path)
    compare.add_argument("test", type=Path)
    compare.add_argument("-o", "--output", type=Path, default=Path("scanwitness-output"))
    compare.add_argument("-c", "--config", type=Path)
    compare.add_argument(
        "--no-embed",
        action="store_true",
        help="link artifacts instead of embedding them",
    )
    compare.add_argument("--fail-on-warn", action="store_true")
    compare.add_argument("--json", action="store_true", help="print the result as JSON")
    compare.add_argument("-v", "--verbose", action="store_true")

    list_kpis = subparsers.add_parser("list-kpis", help="show active KPI plugins")
    list_kpis.add_argument("-c", "--config", type=Path)

    subparsers.add_parser("doctor", help="show runtime and optional dependency status")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "doctor":
            return _doctor()
        config = ComparisonConfig.from_json(args.config) if args.config else ComparisonConfig()
        if args.command == "list-kpis":
            comparator = ScanWitnessComparator(config)
            for plugin in comparator.registry.plugins:
                print(f"{plugin.kpi_id}\t{plugin.display_name}")
            return 0
        if args.no_embed:
            config = replace(config, embed_artifacts=False)
        result = ScanWitnessComparator(config, verbose=args.verbose).compare(
            args.reference,
            args.test,
            args.output,
        )
        if args.json:
            print(json.dumps(result.to_dict(), indent=2))
        else:
            print(f"{result.overall_status}: {result.report_path}")
        if result.overall_status == "FAIL":
            return 2
        if result.overall_status == "WARN" and args.fail_on_warn:
            return 2
        return 0
    except (ScanWitnessError, OSError, ValueError) as exc:
        print(f"scanwitness: error: {exc}", file=sys.stderr)
        return 1


def _doctor() -> int:
    print(f"Python\t{platform.python_version()}")
    for dependency in ("numpy", "scipy", "open3d", "robotframework"):
        try:
            installed = version(dependency)
        except PackageNotFoundError:
            installed = "not installed"
        print(f"{dependency}\t{installed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
