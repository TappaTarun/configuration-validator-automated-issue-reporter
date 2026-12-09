"""Command-line entry point for the configuration validator."""

import argparse
import json
import logging
import sys
from pathlib import Path

from validator import load_json, save_report, store_run, validate_config

LOGGER = logging.getLogger(__name__)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a JSON service configuration.")
    parser.add_argument("config", help="Path to the JSON configuration file")
    parser.add_argument("--report", default="validation-report.json", help="Output report path")
    parser.add_argument("--database", default="validation-history.db", help="SQLite history database path")
    args = parser.parse_args()

    try:
        config = load_json(args.config)
    except FileNotFoundError:
        print(f"ERROR: File not found: {args.config}", file=sys.stderr)
        return 2
    except json.JSONDecodeError as exc:
        print(f"ERROR: Invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"ERROR: Could not read configuration: {exc}", file=sys.stderr)
        return 2

    issues = validate_config(config)
    try:
        save_report(issues, args.report)
        run_id = store_run(args.database, str(Path(args.config)), issues)
    except OSError as exc:
        print(f"ERROR: Could not write output: {exc}", file=sys.stderr)
        return 2

    errors = sum(issue.severity == "ERROR" for issue in issues)
    warnings = sum(issue.severity == "WARNING" for issue in issues)

    print(f"Validation {'PASSED' if errors == 0 else 'FAILED'}")
    print(f"Errors: {errors} | Warnings: {warnings} | Run ID: {run_id}")
    print(f"Report: {args.report}")
    print(f"History database: {args.database}")

    for issue in issues:
        print(f"[{issue.severity}] {issue.location} ({issue.code}): {issue.message}")

    return 0 if errors == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
