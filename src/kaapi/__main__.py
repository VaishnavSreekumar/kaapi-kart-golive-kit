"""Cross-platform CLI entry point: python -m kaapi <command>."""

from __future__ import annotations

import argparse
import subprocess
import sys


def run_clean_data() -> int:
    """Run customer data cleaning (Phase 2)."""
    from kaapi.clean import clean_customers

    clean_customers()
    print("clean-data: wrote outputs to data/clean/")
    return 0


def run_points() -> int:
    """Run loyalty points calculation (Phase 3)."""
    from kaapi.loyalty import run_loyalty

    run_loyalty()
    print("points: wrote output/ananya_ledger.csv")
    return 0


def run_report() -> int:
    """Run HTML/PDF report generation (Phase 5)."""
    from kaapi.report import generate_report

    html_path, pdf_path = generate_report()
    print(f"report: wrote {html_path} and {pdf_path}")
    return 0


def run_tests() -> int:
    """Run pytest test suite."""
    return subprocess.call([sys.executable, "-m", "pytest"])


def run_all() -> int:
    """Run clean-data, points, report, and test in sequence."""
    for step in (run_clean_data, run_points, run_report, run_tests):
        code = step()
        if code != 0:
            return code
    return 0


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments and dispatch to the selected pipeline step."""
    parser = argparse.ArgumentParser(prog="kaapi", description="Kaapi Kart go-live kit CLI")
    parser.add_argument(
        "command",
        choices=["clean-data", "points", "report", "test", "all"],
        help="Pipeline command to run",
    )
    args = parser.parse_args(argv)

    dispatch = {
        "clean-data": run_clean_data,
        "points": run_points,
        "report": run_report,
        "test": run_tests,
        "all": run_all,
    }
    return dispatch[args.command]()


if __name__ == "__main__":
    raise SystemExit(main())
