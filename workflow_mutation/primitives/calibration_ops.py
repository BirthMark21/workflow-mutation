"""Calibration primitives — isotonic regression + ECE / Brier.

Production uses sklearn's IsotonicRegression; this primitive supplies a
~30-line Pool-Adjacent-Violators implementation that's deterministic and
dependency-free.
"""

from __future__ import annotations


def calibrate_isotonic(
    raw_scores: list[float], outcomes: list[int]
) -> tuple[list[float], list[float]]:
    """Pool-Adjacent-Violators isotonic regression.

    Args:
        raw_scores: probability-like scores in [0, 1]
        outcomes: matching observed 0/1 outcomes
    Returns: (knot_x_sorted, knot_y_calibrated)
    """
    if not raw_scores or len(raw_scores) != len(outcomes):
        return ([], [])
    pairs = sorted(zip(raw_scores, outcomes, strict=True))
    xs = [p[0] for p in pairs]
    ys = [float(p[1]) for p in pairs]
    weights = [1.0] * len(ys)
    # PAV
    i = 0
    while i < len(ys) - 1:
        if ys[i] <= ys[i + 1]:
            i += 1
            continue
        # Pool [i, i+1] and back-propagate
        total_w = weights[i] + weights[i + 1]
        merged = (weights[i] * ys[i] + weights[i + 1] * ys[i + 1]) / total_w
        ys[i] = ys[i + 1] = merged
        weights[i] = weights[i + 1] = total_w
        if i > 0:
            i -= 1
        else:
            i = 0
    return (xs, ys)


def apply_calibration(
    raw: float, *, knots_x: list[float], knots_y: list[float]
) -> float:
    """Look up a raw score on a fitted isotonic curve."""
    if not knots_x:
        return raw
    if raw <= knots_x[0]:
        return knots_y[0]
    if raw >= knots_x[-1]:
        return knots_y[-1]
    # Binary search for surrounding knot pair
    lo, hi = 0, len(knots_x) - 1
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if knots_x[mid] <= raw:
            lo = mid
        else:
            hi = mid
    x0, x1 = knots_x[lo], knots_x[hi]
    y0, y1 = knots_y[lo], knots_y[hi]
    if x1 == x0:
        return y0
    return y0 + (raw - x0) * (y1 - y0) / (x1 - x0)


def expected_calibration_error(
    raw_scores: list[float], outcomes: list[int], *, n_bins: int = 10
) -> float:
    if not raw_scores:
        return 0.0
    bins: list[list[tuple[float, int]]] = [[] for _ in range(n_bins)]
    for r, o in zip(raw_scores, outcomes, strict=True):
        b = min(n_bins - 1, max(0, int(r * n_bins)))
        bins[b].append((r, o))
    total = len(raw_scores)
    ece = 0.0
    for bucket in bins:
        if not bucket:
            continue
        avg_conf = sum(r for r, _ in bucket) / len(bucket)
        avg_acc = sum(o for _, o in bucket) / len(bucket)
        ece += (len(bucket) / total) * abs(avg_conf - avg_acc)
    return ece


def brier_score(raw_scores: list[float], outcomes: list[int]) -> float:
    if not raw_scores:
        return 0.0
    n = len(raw_scores)
    return sum((r - o) ** 2 for r, o in zip(raw_scores, outcomes, strict=True)) / n
