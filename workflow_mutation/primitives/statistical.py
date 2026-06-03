"""Statistical primitives — temporal + frequency analysis across instances."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from datetime import datetime
from typing import Any


def time_of_day_histogram(timestamps: list[datetime]) -> dict[int, int]:
    """Hour-of-day histogram (0..23)."""
    counter: Counter[int] = Counter()
    for ts in timestamps:
        counter[ts.hour] += 1
    return dict(counter)


def day_of_week_distribution(timestamps: list[datetime]) -> dict[int, int]:
    """Day-of-week histogram (Monday=0 .. Sunday=6)."""
    counter: Counter[int] = Counter()
    for ts in timestamps:
        counter[ts.weekday()] += 1
    return dict(counter)


def detect_cadence(timestamps: list[datetime]) -> str | None:
    """Infer a cadence label from a series of timestamps.

    Returns one of: 'daily', 'weekday', 'weekly', 'monthly', 'quarterly', or None.
    Conservative: requires at least 4 timestamps and a tight cluster pattern.
    """
    if len(timestamps) < 4:
        return None
    sorted_ts = sorted(timestamps)
    window_days = (sorted_ts[-1] - sorted_ts[0]).days
    if window_days <= 0:
        return None

    runs_per_year = float(len(timestamps)) * 365.0 / max(window_days, 1)
    weekdays = day_of_week_distribution(timestamps)
    weekend_share = (
        weekdays.get(5, 0) + weekdays.get(6, 0)
    ) / max(sum(weekdays.values()), 1)

    if runs_per_year >= 200 and weekend_share < 0.1:
        return "weekday"
    if runs_per_year >= 250:
        return "daily"
    if 40 <= runs_per_year < 200:
        return "weekly"
    if 8 <= runs_per_year < 40:
        return "monthly"
    if 2 <= runs_per_year < 8:
        return "quarterly"
    return None


def extract_varying_values(
    rows: list[dict[str, Any]], field: str
) -> list[Any]:
    """Distinct values seen across N instances for one named field."""
    seen: list[Any] = []
    for r in rows:
        v = r.get(field)
        if v is not None and v not in seen:
            seen.append(v)
    return seen


def compute_quantiles(
    values: Iterable[float], qs: list[float] = (0.5, 0.95, 0.99)  # type: ignore[assignment]
) -> dict[float, float]:
    """Naive quantile computation (good enough for telemetry-scale arrays)."""
    arr = sorted(values)
    n = len(arr)
    if n == 0:
        return {q: 0.0 for q in qs}
    out: dict[float, float] = {}
    for q in qs:
        idx = min(n - 1, max(0, int(round(q * (n - 1)))))
        out[q] = float(arr[idx])
    return out
