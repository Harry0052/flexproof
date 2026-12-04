"""Generate browser evidence bundles from real historical BDG2 readings."""
from __future__ import annotations

import argparse
import csv
import json
import shutil
from datetime import datetime
from html import escape
from pathlib import Path

from fetch_data import REV, SHA256, fetch
from flexproof.finding import finding_copy, placebo_severity
from flexproof.replay import METER, assess, extract

ROOT = Path(__file__).resolve().parents[1]
# Fixed audit windows on meter history. None is a documented dispatch.
WINDOWS = (
    ("February 15 · Afternoon replay", "2017-02-15T14:00:00", 3),
    ("January 18 · Reference replay", "2017-01-18T14:00:00", 3),
    ("February 14 · Data gap", "2017-02-14T18:00:00", 3),
)


def normalize_base(base: str) -> str:
    base = (base or "/").strip()
    if not base.startswith("/") or any(char in base for char in " \"'<>\\"):
        raise ValueError("Base path must be an absolute URL path")
    if not base.endswith("/"):
        base += "/"
    return base


def render_page(template: str, base: str, headline: dict, sha256: str) -> str:
    facts = []
    for fact in headline["facts"]:
        facts.append(
            "<div>"
            f"<dt>{escape(fact['label'])}</dt>"
            f"<dd>{escape(fact['value'])}</dd>"
            "</div>"
        )
    replacements = {
        "__BASE_HREF__": escape(base, quote=True),
        "__FINDING_COUNT__": escape(headline["count_label"]),
        "__FINDING_TITLE__": escape(headline["title"]),
        "__FINDING_BODY__": escape(headline["body"]),
        "__FINDING_ROWS__": escape(headline["rows_label"]),
        "__FINDING_SHA__": escape(sha256),
        "__FINDING_FACTS__": "".join(facts),
        "__FINDING_SVG__": headline["svg"],
    }
    page = template
    for token, value in replacements.items():
        if token not in page:
            raise ValueError(f"Demo template is missing {token}")
        page = page.replace(token, value)
    if "__FINDING_" in page or "__BASE_HREF__" in page:
        raise ValueError("Demo template still contains an unreplaced token")
    return page


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=Path("out/electricity.csv"))
    parser.add_argument("--output", type=Path, default=Path("dist"))
    parser.add_argument("--base", default="/", help="Absolute base path, for example /flexproof/")
    args = parser.parse_args()
    base = normalize_base(args.base)
    records = extract(fetch(args.archive), METER, "source-label")
    windows = [{"label": label, **assess(records, datetime.fromisoformat(when), duration)}
               for label, when, duration in WINDOWS]
    primary = next((window for window in windows if placebo_severity(window)), None)
    if primary is None:
        raise SystemExit("No reviewed window has a historical-error finding")
    headline = finding_copy(placebo_severity(primary), METER, len(records))
    evidence = {
        "schema": "flexproof.evidence.v1",
        "meter": METER,
        "source_clock": "Timestamp labels as published",
        "source_url": "https://doi.org/10.1038/s41597-020-00712-x",
        "source_revision": REV,
        "source_sha256": SHA256,
        "license": "CC BY-SA 4.0 (adapted metered data); MIT (code)",
        "metered_hours": len(records),
        "headline": {key: value for key, value in headline.items() if key != "svg"},
        "windows": windows,
    }
    args.output.mkdir(exist_ok=True, parents=True)
    template = (ROOT / "demo" / "index.html").read_text(encoding="utf-8")
    (args.output / "index.html").write_text(render_page(template, base, headline, SHA256), encoding="utf-8")
    for filename in ("style.css", "app.js", "favicon.svg"):
        shutil.copyfile(ROOT / "demo" / filename, args.output / filename)
    (args.output / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n")
    for index, window in enumerate(evidence["windows"], start=1):
        with (args.output / f"window-{index}.csv").open("w", newline="") as target:
            writer = csv.writer(target)
            writer.writerow(["source_timestamp", "observed_kwh", "baseline_kwh", "signed_delta_kwh"])
            writer.writerows([r["timestamp"], r["observed"], r["baseline"], r.get("delta")] for r in window["intervals"])
    (args.output / ".nojekyll").touch()
    print(f"Built {len(WINDOWS)} evidence windows from {len(records):,} observed hourly intervals.")


if __name__ == "__main__":
    main()
