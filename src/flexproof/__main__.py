import argparse
import json
from pathlib import Path

from .replay import assess, extract, valid_hour


def main():
    parser = argparse.ArgumentParser(description="Replay an hourly electricity meter baseline.")
    parser.add_argument("csv", type=Path, help="CSV with timestamp and kwh columns")
    parser.add_argument("--start", required=True, help="ISO 8601 event start with explicit offset")
    parser.add_argument("--hours", required=True, type=int)
    parser.add_argument("--column", default="kwh")
    args = parser.parse_args()
    try:
        report = assess(extract(args.csv, args.column, "UTC"), valid_hour(args.start, "UTC"), args.hours)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "available" else 2


if __name__ == "__main__":
    raise SystemExit(main())
