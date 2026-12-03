"""Hourly median baseline, held-out placebo diagnostics, and replayable evidence."""
from __future__ import annotations

import csv
import hashlib
import json
import statistics as st
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

HOUR = timedelta(hours=1)
WEEK = timedelta(weeks=1)
ZERO = Decimal(0)
TRAIN_WEEKS = 12
CALIBRATION_WEEKS = 16
MIN_HISTORY = 6
MIN_PLACEBOS = 8
METER = "Panther_office_Catherine"


@dataclass(frozen=True)
class Reading:
    when: datetime
    kwh: Decimal


def valid_hour(iso, clock):
    timestamp = datetime.fromisoformat(iso)
    if clock == "UTC":
        if timestamp.utcoffset() is None:
            raise ValueError("An explicit UTC offset is required for this input")
        timestamp = timestamp.astimezone(timezone.utc)
    elif clock == "source-label":
        if timestamp.utcoffset() is not None:
            raise ValueError("The published source clock must not carry an invented UTC offset")
    else:
        raise ValueError("Clock must be UTC or source-label")
    if timestamp.minute or timestamp.second or timestamp.microsecond:
        raise ValueError("Timestamps must align to the top of an hour")
    return timestamp


def extract(path: Path, column: str, clock: str):
    readings = []
    with path.open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None or not {"timestamp", column}.issubset(reader.fieldnames):
            raise ValueError("Expected timestamp and energy column")
        for n, row in enumerate(reader, 2):
            text = row[column]
            if text is None:
                raise ValueError(f"Row {n}: truncated row")
            when = valid_hour(row["timestamp"], clock)
            if not text.strip():
                continue
            try:
                energy = Decimal(text)
            except InvalidOperation as exc:
                raise ValueError(f"Row {n}: invalid energy") from exc
            if not energy.is_finite() or energy < 0:
                raise ValueError(f"Row {n}: expected finite, non-negative kWh")
            readings.append(Reading(when, energy))
    return readings


def iso(when):
    return when.isoformat()


def f(value):
    return float(value)


def series_lookup(readings):
    grouped = defaultdict(list)
    for record in readings:
        grouped[record.when].append(record.kwh)
    return grouped


def slots(start, hours):
    return [start + HOUR * offset for offset in range(hours)]


def prediction(grouped, event_start, timestamp):
    examples = []
    for weeks in range(TRAIN_WEEKS, 0, -1):
        t = timestamp - WEEK * weeks
        values = grouped.get(t, ())
        if t < event_start and len(values) == 1:
            examples.append((t, values[0]))
    if len(examples) < MIN_HISTORY:
        return None, examples
    return st.median(kwh for _, kwh in examples), examples


def assess(readings, start, hours):
    if not 1 <= hours <= 24:
        raise ValueError("Event duration must be between 1 and 24 hourly intervals")
    start = valid_hour(start.isoformat(), "UTC" if start.utcoffset() is not None else "source-label")
    grouped = series_lookup(readings)
    event = slots(start, hours)
    issues, evidence, actual, predicted = [], [], [], []
    for when in event:
        values = grouped.get(when, ())
        estimate, sample = prediction(grouped, start, when)
        if not values:
            issues.append({"timestamp": iso(when), "reason": "Missing measured interval"})
        if len(values) > 1:
            issues.append({"timestamp": iso(when), "reason": "Duplicate measured intervals"})
        if estimate is None:
            issues.append({"timestamp": iso(when), "reason": "Insufficient same-hour history"})
        actual.append(values[0] if len(values) == 1 else None)
        predicted.append(estimate)
        evidence.append({
            "timestamp": iso(when),
            "observed": f(actual[-1]) if actual[-1] is not None else None,
            "baseline": f(estimate) if estimate is not None else None,
            "comparison_mean": f(st.mean(kwh for _, kwh in sample)) if estimate is not None else None,
            "sample": [[iso(t), f(kwh)] for t, kwh in sample],
        })
    fingerprint = hashlib.sha256(json.dumps([row["sample"] for row in evidence], separators=(",", ":")).encode()).hexdigest()
    common = {
        "start": iso(start),
        "end": iso(start + hours * HOUR),
        "hours": hours,
        "model": "Same weekday/hour median, prior 12 weeks",
        "training_sha256": fingerprint,
        "complete_hours": sum(v is not None for v in actual),
        "issues": issues,
        "intervals": evidence,
    }
    if issues:
        return {**common, "status": "insufficient", "summary": None, "diagnostics": None}
    delta = sum(predicted) - sum(actual)
    for row, p, a in zip(evidence, predicted, actual, strict=True):
        row["delta"] = f(p - a)
    frozen = []
    residuals = []
    comparisons = []
    actuals = []
    for week in range(CALIBRATION_WEEKS, 0, -1):
        trial_start = start - week * WEEK
        trial = []
        for t in slots(trial_start, hours):
            observed = grouped.get(t, ())
            estimate, sample = prediction(grouped, trial_start, t)
            if t >= start or len(observed) != 1 or estimate is None:
                break
            trial.append((observed[0], estimate, st.mean(kwh for _, kwh in sample)))
        if len(trial) != hours:
            continue
        errors = [p - a for a, p, _ in trial]
        residuals.extend(errors)
        comparisons.extend(p - a for a, _, p in trial)
        actuals.extend(a for a, _, _ in trial)
        frozen.append({
            "start": iso(trial_start), "total_error_kwh": f(sum(errors)),
            "intervals": [[f(a), f(p), f(mean)] for a, p, mean in trial],
        })
    diagnostic = {"complete_placebo_windows": len(frozen), "placebos": frozen}
    interval = None
    if len(frozen) >= MIN_PLACEBOS:
        rmse = (st.mean(v*v for v in residuals)).sqrt()
        ref = (st.mean(v*v for v in comparisons)).sqrt()
        error_blocks = sorted(Decimal(str(row["total_error_kwh"])) for row in frozen)
        # The observed historical residual envelope describes sensitivity, not confidence.
        most_positive_error = max(error_blocks)
        most_negative_error = min(error_blocks)
        interval = [f(delta - most_positive_error), f(delta - most_negative_error)]
        level = st.mean(actuals)
        diagnostic |= {
            "rmse_kwh": f(rmse),
            "comparator_rmse_kwh": f(ref),
            "cvrmse_pct": f(100 * rmse / level) if level > 0 else None,
            "nmbe_pct": f(100 * st.mean(residuals) / level) if level > 0 else None,
            "error_envelope_kwh": [f(most_negative_error), f(most_positive_error)],
        }
    summary = {
        "baseline_kwh": f(sum(predicted)),
        "observed_kwh": f(sum(actual)),
        "signed_delta_kwh": f(delta),
        "mean_delta_kw": f(delta / hours),
        "historical_error_sensitivity_kwh": interval,
    }
    return {**common, "status": "available", "summary": summary, "diagnostics": diagnostic}
