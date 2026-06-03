"""Information-theoretic primitives — entropy, mutual information, compressibility."""

from __future__ import annotations

import math
import zlib
from collections import Counter
from collections.abc import Iterable


def sequence_entropy(seq: Iterable[str]) -> float:
    """Shannon entropy of a symbol sequence, in bits."""
    counts = Counter(seq)
    total = sum(counts.values())
    if total == 0:
        return 0.0
    return -sum(
        (c / total) * math.log2(c / total) for c in counts.values() if c > 0
    )


def mutual_information(a: list[str], b: list[str]) -> float:
    """Mutual information between two aligned symbol sequences (bits)."""
    if not a or len(a) != len(b):
        return 0.0
    pa = Counter(a)
    pb = Counter(b)
    pab: Counter[tuple[str, str]] = Counter(zip(a, b, strict=True))
    n = len(a)
    mi = 0.0
    for (x, y), nxy in pab.items():
        pxy = nxy / n
        px = pa[x] / n
        py = pb[y] / n
        if px > 0 and py > 0 and pxy > 0:
            mi += pxy * math.log2(pxy / (px * py))
    return mi


def compressibility_score(text: str) -> float:
    """0 = highly redundant, 1 = incompressible."""
    if not text:
        return 0.0
    raw = text.encode("utf-8")
    if not raw:
        return 0.0
    compressed = zlib.compress(raw)
    return min(1.0, len(compressed) / max(1, len(raw)))
