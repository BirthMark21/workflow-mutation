"""Lookup primitives — fast index lookups + small probabilistic structures."""

from __future__ import annotations

import hashlib
from collections import defaultdict
from typing import Any

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.step import Step


def lookup_taxonomy(
    taxonomy: dict[str, Any], key: str, default: Any = None
) -> Any:
    """Plain dict lookup with deterministic default."""
    return taxonomy.get(key, default)


def lookup_api_swap(
    api_swap_registry: dict[str, dict[str, Any]], domain: str
) -> dict[str, Any] | None:
    for k, entry in api_swap_registry.items():
        if k in domain:
            return entry
    return None


def lookup_destructive(
    destructive: dict[str, list[str]], app_family: str, action_keyword: str
) -> bool:
    keywords = destructive.get(app_family, [])
    return any(k.lower() in action_keyword.lower() for k in keywords)


def index_by_action_type(w: Workflow) -> dict[str, list[Step]]:
    out: dict[str, list[Step]] = defaultdict(list)
    for s in w.steps:
        out[s.action_type].append(s)
    return dict(out)


def index_by_app(w: Workflow) -> dict[str, list[Step]]:
    out: dict[str, list[Step]] = defaultdict(list)
    for s in w.steps:
        out[s.app_family].append(s)
    return dict(out)


class BloomFilter:
    """Tiny Bloom filter (stdlib hashlib). For dedup of seen step targets."""

    def __init__(self, size: int = 1024, hashes: int = 3) -> None:
        self._bits = bytearray((size + 7) // 8)
        self._size = size
        self._hashes = hashes

    def _idx(self, item: str, salt: int) -> int:
        h = hashlib.sha256(f"{salt}:{item}".encode()).digest()
        return int.from_bytes(h[:4], "big") % self._size

    def add(self, item: str) -> None:
        for s in range(self._hashes):
            i = self._idx(item, s)
            self._bits[i // 8] |= 1 << (i % 8)

    def __contains__(self, item: str) -> bool:
        for s in range(self._hashes):
            i = self._idx(item, s)
            if not (self._bits[i // 8] & (1 << (i % 8))):
                return False
        return True


def locality_sensitive_hash(text: str, *, buckets: int = 32) -> int:
    """Deterministic LSH bucket assignment (good enough for near-dup batching)."""
    h = hashlib.md5(text.encode("utf-8")).digest()
    return int.from_bytes(h[:2], "big") % buckets
