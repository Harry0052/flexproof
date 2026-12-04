"""First-screen finding for one reviewed window.

Numbers come from an ``assess`` report. This module does not fit a model.
"""
from __future__ import annotations

from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from html import escape


def _quantize(value, places: str) -> Decimal:
    return Decimal(str(value)).quantize(Decimal(places), rounding=ROUND_HALF_UP)


def _pretty(value, places: str) -> str:
    return f"{_quantize(value, places):+f}".replace("-", "−")


def _plain(value, places: str) -> str:
    return f"{_quantize(value, places):f}"


def daypart(hour: int) -> str:
    if 12 <= hour < 17:
        return "afternoons"
    if 5 <= hour < 12:
        return "mornings"
    if 17 <= hour < 22:
        return "evenings"
    return "nights"


def placebo_severity(report):
    """Count earlier windows whose absolute error is at least this window's."""
    summary = report.get("summary")
    diagnostics = report.get("diagnostics") or {}
    placebos = diagnostics.get("placebos") or []
    if report.get("status") != "available" or not summary or not placebos:
        return None
    if diagnostics.get("rmse_kwh") is None or summary.get("historical_error_sensitivity_kwh") is None:
        return None
    delta = Decimal(str(summary["signed_delta_kwh"]))
    as_large = sum(abs(Decimal(str(row["total_error_kwh"]))) >= abs(delta) for row in placebos)
    low, high = summary["historical_error_sensitivity_kwh"]
    return {
        "placebo_windows": len(placebos),
        "placebos_at_least_as_large": as_large,
        "direction_robust": not (low < 0 < high),
        "signed_delta_kwh": summary["signed_delta_kwh"],
        "observed_kwh": summary["observed_kwh"],
        "baseline_kwh": summary["baseline_kwh"],
        "mean_delta_kw": summary["mean_delta_kw"],
        "error_envelope_kwh": list(diagnostics["error_envelope_kwh"]),
        "historical_error_sensitivity_kwh": [low, high],
        "rmse_kwh": diagnostics["rmse_kwh"],
        "comparator_rmse_kwh": diagnostics["comparator_rmse_kwh"],
        "cvrmse_pct": diagnostics["cvrmse_pct"],
        "nmbe_pct": diagnostics["nmbe_pct"],
        "start": report["start"],
        "end": report["end"],
        "placebo_errors_kwh": [row["total_error_kwh"] for row in placebos],
    }


def _spread_svg(stats) -> str:
    errors = stats["placebo_errors_kwh"]
    delta = stats["signed_delta_kwh"]
    low = min([0, delta, *errors])
    high = max([0, delta, *errors])
    span = high - low or 1
    pad = span * 0.08
    low -= pad
    high += pad
    left, right = 48, 680
    width = right - left

    def x(value):
        return left + (value - low) / (high - low) * width

    zero = x(0)
    mark = x(delta)
    label_anchor = "middle"
    label_x = mark
    if mark > right - 88:
        label_anchor = "end"
    elif mark < left + 88:
        label_anchor = "start"
    dots = []
    for index, error in enumerate(errors):
        cy = 86 + (index % 5) * 6
        dots.append(
            f'<circle cx="{x(error):.1f}" cy="{cy}" r="4.5" fill="#8d6844"/>'
        )
    low_error = min(errors)
    high_error = max(errors)
    low_anchor = "start" if x(low_error) < left + 36 else "middle"
    high_anchor = "end" if x(high_error) > right - 36 else "middle"
    envelope_low = _pretty(low_error, "0.00001")
    envelope_high = _pretty(high_error, "0.00001")
    delta_label = _pretty(delta, "0.0001")
    return (
        '<svg viewBox="0 0 720 168" role="img" '
        f'aria-label="Sixteen earlier window errors. This window is {escape(delta_label)} kWh, inside that spread.">'
        "<title>Earlier-window errors and this window</title>"
        f'<line x1="{left}" y1="128" x2="{right}" y2="128" stroke="#cfc6b8" stroke-width="1"/>'
        f'<line x1="{zero:.1f}" y1="36" x2="{zero:.1f}" y2="128" stroke="#1c2421" stroke-width="1.25"/>'
        f'<text x="{zero:.1f}" y="146" text-anchor="middle" fill="#3e4a44" font-size="12">0</text>'
        f'<text x="{x(low_error):.1f}" y="146" text-anchor="{low_anchor}" fill="#3e4a44" font-size="12">{escape(envelope_low)}</text>'
        f'<text x="{x(high_error):.1f}" y="146" text-anchor="{high_anchor}" fill="#3e4a44" font-size="12">{escape(envelope_high)}</text>'
        + "".join(dots)
        + f'<line x1="{mark:.1f}" y1="40" x2="{mark:.1f}" y2="128" stroke="#1b4d3e" stroke-width="1.5"/>'
        f'<polygon points="{mark:.1f},48 {mark + 7:.1f},58 {mark:.1f},68 {mark - 7:.1f},58" fill="#1b4d3e"/>'
        f'<text x="{label_x:.1f}" y="22" text-anchor="{label_anchor}" fill="#1b4d3e" font-size="13" font-weight="700">this window {escape(delta_label)}</text>'
        '<text x="680" y="22" text-anchor="end" fill="#5c675f" font-size="11">kWh</text>'
        "</svg>"
    )


def finding_copy(stats, meter: str, metered_hours: int) -> dict:
    start = datetime.fromisoformat(stats["start"])
    end = datetime.fromisoformat(stats["end"])
    observed = _plain(stats["observed_kwh"], "0.0001")
    baseline = _plain(stats["baseline_kwh"], "0.0001")
    delta = _pretty(stats["signed_delta_kwh"], "0.0001")
    envelope_low = _pretty(stats["error_envelope_kwh"][0], "0.00001")
    envelope_high = _pretty(stats["error_envelope_kwh"][1], "0.00001")
    sense_low = _pretty(stats["historical_error_sensitivity_kwh"][0], "0.00001")
    sense_high = _pretty(stats["historical_error_sensitivity_kwh"][1], "0.00001")
    rmse = _plain(stats["rmse_kwh"], "0.0001")
    comparator = _plain(stats["comparator_rmse_kwh"], "0.0001")
    count = stats["placebos_at_least_as_large"]
    total = stats["placebo_windows"]
    when = (
        f"{start.day} {start.strftime('%B %Y')}, "
        f"{start.strftime('%H:%M')}–{end.strftime('%H:%M')}"
    )
    robust = (
        "The sensitivity range stays on one side of zero, so the sign survives this historical envelope."
        if stats["direction_robust"]
        else "The sensitivity range crosses zero, so the sign is not robust."
    )
    body = (
        f"On {when} on the published source clock, {meter} used {observed} kWh. "
        f"The median of that weekday and hour over the prior 12 weeks, using only earlier readings, "
        f"was {baseline} kWh. The signed difference is {delta} kWh. "
        f"The same fit on the {total} preceding {start.strftime('%A')} windows produced an absolute error "
        f"at least that large {count} times. Those window errors ran from {envelope_low} to {envelope_high} kWh. "
        f"Subtracting that observed envelope from the difference leaves {sense_low} to {sense_high} kWh. "
        f"{robust} This is a historical residual range, not a confidence interval, a curtailment, or a settlement."
    )
    return {
        **stats,
        "meter": meter,
        "metered_hours": metered_hours,
        "count_label": f"{count} of {total}",
        "title": (
            f"Earlier {start.strftime('%A')} {daypart(start.hour)} "
            "were at least this far from the baseline"
        ),
        "body": body,
        "rows_label": f"{metered_hours:,}",
        "facts": [
            {"label": "Signed difference", "value": f"{delta} kWh"},
            {"label": "Measured → baseline", "value": f"{observed} → {baseline} kWh"},
            {"label": "Earlier-window errors", "value": f"{envelope_low} to {envelope_high} kWh"},
            {"label": "Interval RMSE, median vs mean", "value": f"{rmse} vs {comparator} kWh"},
        ],
        "svg": _spread_svg(stats),
    }
