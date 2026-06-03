"""Sequence primitives — operations over ordered lists of steps."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


def find_runs(
    items: list[T],
    predicate: Callable[[T], bool],
    *,
    min_length: int = 1,
) -> list[tuple[int, int]]:
    """Find contiguous runs of items satisfying `predicate`.

    Returns a list of (start_index, end_index_exclusive) pairs covering each
    maximal run of length >= min_length.

    Pure, deterministic, O(N) time, O(1) extra memory per run.
    """
    runs: list[tuple[int, int]] = []
    n = len(items)
    i = 0
    while i < n:
        if not predicate(items[i]):
            i += 1
            continue
        start = i
        while i < n and predicate(items[i]):
            i += 1
        if i - start >= min_length:
            runs.append((start, i))
    return runs


def find_repeated_subsequences(
    items: list[str], *, min_length: int = 2, min_repeats: int = 2
) -> list[tuple[tuple[str, ...], int]]:
    """All subsequences of length >= min_length appearing >= min_repeats times.

    Returns sorted-by-occurrence list of (subseq, count) tuples.
    """
    n = len(items)
    counts: Counter[tuple[str, ...]] = Counter()
    for length in range(min_length, n + 1):
        for i in range(n - length + 1):
            counts[tuple(items[i : i + length])] += 1
    return sorted(
        ((k, v) for k, v in counts.items() if v >= min_repeats),
        key=lambda kv: (-kv[1], -len(kv[0])),
    )


def longest_common_subsequence(a: list[str], b: list[str]) -> list[str]:
    n, m = len(a), len(b)
    if n == 0 or m == 0:
        return []
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n):
        for j in range(m):
            if a[i] == b[j]:
                dp[i + 1][j + 1] = dp[i][j] + 1
            else:
                dp[i + 1][j + 1] = max(dp[i + 1][j], dp[i][j + 1])
    i, j = n, m
    out: list[str] = []
    while i > 0 and j > 0:
        if a[i - 1] == b[j - 1]:
            out.append(a[i - 1])
            i -= 1
            j -= 1
        elif dp[i - 1][j] >= dp[i][j - 1]:
            i -= 1
        else:
            j -= 1
    return list(reversed(out))


def edit_distance(a: str, b: str) -> int:
    n, m = len(a), len(b)
    if n == 0:
        return m
    if m == 0:
        return n
    prev = list(range(m + 1))
    for i in range(n):
        cur = [i + 1] + [0] * m
        for j in range(m):
            cost = 0 if a[i] == b[j] else 1
            cur[j + 1] = min(cur[j] + 1, prev[j + 1] + 1, prev[j] + cost)
        prev = cur
    return prev[m]


def find_retry_pattern(
    items: list[str], *, action: str, min_repeats: int = 2
) -> list[tuple[int, int]]:
    """Return runs where the same `action` repeats consecutively (a retry signal)."""
    return find_runs(items, lambda x: x == action, min_length=min_repeats)


def run_length_encode(items: list[str]) -> list[tuple[str, int]]:
    if not items:
        return []
    out: list[tuple[str, int]] = []
    cur = items[0]
    n = 1
    for x in items[1:]:
        if x == cur:
            n += 1
        else:
            out.append((cur, n))
            cur, n = x, 1
    out.append((cur, n))
    return out


def n_gram_frequency(items: list[str], *, n: int = 3) -> dict[tuple[str, ...], int]:
    out: Counter[tuple[str, ...]] = Counter()
    for i in range(len(items) - n + 1):
        out[tuple(items[i : i + n])] += 1
    return dict(out)


def suffix_array_repeats(items: list[str], *, min_length: int = 2) -> list[tuple[str, ...]]:
    """Suffix-array-based repeat detection. Returns repeats of len >= min_length."""
    n = len(items)
    suffixes = sorted(range(n), key=lambda i: items[i:])
    repeats: set[tuple[str, ...]] = set()
    for a, b in zip(suffixes, suffixes[1:], strict=False):
        # Longest common prefix
        i = 0
        while a + i < n and b + i < n and items[a + i] == items[b + i]:
            i += 1
        if i >= min_length:
            repeats.add(tuple(items[a : a + i]))
    return sorted(repeats, key=len, reverse=True)
