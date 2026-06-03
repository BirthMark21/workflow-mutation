"""Tests for calibration primitives."""

from __future__ import annotations

from workflow_mutation.primitives.calibration_ops import (
    apply_calibration,
    brier_score,
    calibrate_isotonic,
    expected_calibration_error,
)


def test_isotonic_monotonicity():
    raw = [0.1, 0.5, 0.9]
    outcomes = [0, 1, 1]
    knots_x, knots_y = calibrate_isotonic(raw, outcomes)
    # ys must be non-decreasing
    for a, b in zip(knots_y, knots_y[1:]):
        assert a <= b


def test_apply_calibration_interpolates():
    knots_x = [0.0, 0.5, 1.0]
    knots_y = [0.0, 0.6, 1.0]
    assert apply_calibration(0.25, knots_x=knots_x, knots_y=knots_y) == 0.3
    assert apply_calibration(0.0, knots_x=knots_x, knots_y=knots_y) == 0.0
    assert apply_calibration(1.0, knots_x=knots_x, knots_y=knots_y) == 1.0


def test_ece_zero_when_perfectly_calibrated():
    raw = [0.0, 1.0, 0.0, 1.0]
    outcomes = [0, 1, 0, 1]
    assert expected_calibration_error(raw, outcomes, n_bins=2) == 0.0


def test_brier_score_perfect():
    assert brier_score([0.0, 1.0], [0, 1]) == 0.0
    assert brier_score([1.0, 0.0], [0, 1]) > 0.5
