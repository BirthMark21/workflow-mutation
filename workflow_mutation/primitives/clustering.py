"""Clustering primitives — cross-staff workflow grouping (DBSCAN-lite).

Pure stdlib implementation. For production-scale runs the SDD calls for
sklearn DBSCAN; this primitive supplies the same algorithm in <100 lines.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


def dbscan(
    items: list[T],
    *,
    distance: Callable[[T, T], float],
    eps: float,
    min_pts: int,
) -> list[int]:
    """Return cluster labels (-1 = noise) the same length as `items`.

    Deterministic for a deterministic `distance`.
    """
    n = len(items)
    labels: list[int] = [-1] * n
    visited = [False] * n
    cluster_id = -1

    def neighbors(i: int) -> list[int]:
        return [j for j in range(n) if i != j and distance(items[i], items[j]) <= eps]

    for i in range(n):
        if visited[i]:
            continue
        visited[i] = True
        nb = neighbors(i)
        if len(nb) < min_pts - 1:
            labels[i] = -1
            continue
        cluster_id += 1
        labels[i] = cluster_id
        queue = list(nb)
        while queue:
            j = queue.pop(0)
            if not visited[j]:
                visited[j] = True
                nb_j = neighbors(j)
                if len(nb_j) >= min_pts - 1:
                    queue.extend([k for k in nb_j if not visited[k]])
            if labels[j] == -1:
                labels[j] = cluster_id
    return labels


def jaccard_distance(a: set[str], b: set[str]) -> float:
    """1 - |A∩B|/|A∪B|. Standard distance metric for set-shaped data."""
    if not a and not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    if union == 0:
        return 1.0
    return 1.0 - (inter / union)


def induce_canonical_template(sequences: list[list[str]]) -> list[str]:
    """LCS-based canonical template across N sequences."""
    if not sequences:
        return []
    canonical = list(sequences[0])
    for seq in sequences[1:]:
        canonical = _lcs(canonical, seq)
    return canonical


def _lcs(a: list[str], b: list[str]) -> list[str]:
    n, m = len(a), len(b)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n):
        for j in range(m):
            if a[i] == b[j]:
                dp[i + 1][j + 1] = dp[i][j] + 1
            else:
                dp[i + 1][j + 1] = max(dp[i + 1][j], dp[i][j + 1])
    # Reconstruct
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


def peer_consensus_score(
    signatures: list[list[str]], target: list[str]
) -> float:
    """Average Jaccard similarity between `target` and each peer signature."""
    if not signatures:
        return 0.0
    t = set(target)
    sims = [1.0 - jaccard_distance(set(p), t) for p in signatures]
    return sum(sims) / len(sims)


def detect_anomaly_vs_peers(
    signatures: list[list[str]], target: list[str], *, threshold: float = 0.3
) -> bool:
    return peer_consensus_score(signatures, target) < threshold
