"""Tests for sequence primitives."""

from __future__ import annotations

from workflow_mutation.primitives.sequence import find_runs


def test_empty_list_returns_empty():
    assert find_runs([], lambda x: True) == []


def test_finds_single_run():
    assert find_runs([0, 1, 1, 1, 0], lambda x: x == 1) == [(1, 4)]


def test_finds_multiple_runs():
    assert find_runs([1, 0, 1, 1, 0, 1, 1, 1], lambda x: x == 1) == [
        (0, 1),
        (2, 4),
        (5, 8),
    ]


def test_min_length_filters_short_runs():
    runs = find_runs([1, 0, 1, 1], lambda x: x == 1, min_length=2)
    assert runs == [(2, 4)]


def test_all_true():
    assert find_runs([1, 1, 1], lambda x: True) == [(0, 3)]


def test_all_false():
    assert find_runs([1, 1, 1], lambda x: False) == []
