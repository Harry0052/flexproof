"""Generate browser evidence bundles from real historical BDG2 readings."""
from __future__ import annotations

import argparse
import csv
import json
import shutil
from datetime import datetime
from pathlib import Path

from fetch_data import REV, SHA256, fetch
from flexproof.replay import METER, assess, extract

ROOT = Path(__file__).resolve().parents[1]
# Fixed audit windows on meter history. None is a documented dispatch.
WINDOWS = (
    ("February 15 · Afternoon replay", "2017-02-15T14:00:00", 3),
    ("January 18 · Reference replay", "2017-01-18T14:00:00", 3),
    ("February 14 · Data gap", "2017-02-14T18:00:00", 3),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=Path("out/electricity.csv"))
    parser.add_argument("--output", type=Path, default=Path("dist"))
    args = parser.parse_args()
    records = extract(fetch(args.archive), METER, "source-label")
    evidence = {
        "schema": "flexproof.evidence.v1",
        "meter": METER,
        "source_clock": "Timestamp labels as published",
        "source_url": "https://doi.org/10.1038/s41597-020-00712-x",
        "source_revision": REV,
        "source_sha256": SHA256,
        "license": "CC BY-SA 4.0 (adapted metered data); MIT (code)",
        "metered_hours": len(records),
        "windows": [{"label": label, **assess(records, datetime.fromisoformat(when), duration)}
                    for label, when, duration in WINDOWS],
    }
    args.output.mkdir(exist_ok=True, parents=True)
    for filename in ("index.html", "style.css", "app.js"):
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
