"""InMemoryProvenanceRepository — list-backed hash-chained log for tests."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from workflow_mutation.application.ports.repositories.provenance_repository import (
    ProvenanceEntry,
)

_GENESIS_HASH = "0" * 64


def _canonical_hash(payload: dict[str, Any], prev_hash: str) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    h = hashlib.sha256()
    h.update(canonical.encode("utf-8"))
    h.update(prev_hash.encode("utf-8"))
    return h.hexdigest()


class InMemoryProvenanceRepository:
    def __init__(self) -> None:
        self._rows: list[dict[str, Any]] = []

    def append(self, entry: dict[str, Any]) -> int:
        prev = self._rows[-1]["row_hash"] if self._rows else _GENESIS_HASH
        canonical = {k: entry.get(k) for k in sorted(entry.keys())}
        row_hash = _canonical_hash(canonical, prev)
        new_id = len(self._rows) + 1
        row = {
            "id": new_id,
            "prev_hash": prev,
            "row_hash": row_hash,
            **entry,
            "tier2_failure_reasons": list(entry.get("tier2_failure_reasons", []) or []),
            "numeric_evidence": dict(entry.get("numeric_evidence", {}) or {}),
        }
        self._rows.append(row)
        return new_id

    def get(self, entry_id: int) -> ProvenanceEntry | None:
        for r in self._rows:
            if r["id"] == entry_id:
                return self._to_entry(r)
        return None

    def list_for_workflow(self, workflow_id: str) -> list[ProvenanceEntry]:
        return [self._to_entry(r) for r in self._rows if r["workflow_id"] == workflow_id]

    def verify_chain(self) -> tuple[bool, list[int]]:
        bad: list[int] = []
        for r in self._rows:
            canonical_keys = sorted(k for k in r if k not in ("id", "prev_hash", "row_hash"))
            canonical = {k: r[k] for k in canonical_keys}
            expected = _canonical_hash(canonical, r["prev_hash"])
            if expected != r["row_hash"]:
                bad.append(int(r["id"]))
        return (len(bad) == 0, bad)

    @staticmethod
    def _to_entry(r: dict[str, Any]) -> ProvenanceEntry:
        return ProvenanceEntry(
            id=int(r["id"]),
            prev_hash=str(r["prev_hash"]),
            row_hash=str(r["row_hash"]),
            mutation_run_id=str(r["mutation_run_id"]),
            workflow_id=str(r["workflow_id"]),
            mutation_name=str(r["mutation_name"]),
            mutation_version=str(r["mutation_version"]),
            match_site=dict(r["match_site"]),
            status=str(r["status"]),
            diff=list(r["diff"]),
            rationale=str(r["rationale"]),
            confidence_raw=r.get("confidence_raw"),
            confidence_calibrated=r.get("confidence_calibrated"),
            weight_at_apply=r.get("weight_at_apply"),
            tier1_passed=bool(r["tier1_passed"]),
            tier2_passed=bool(r["tier2_passed"]),
            tier2_failure_reasons=list(r["tier2_failure_reasons"]),
            heuristic_score=r.get("heuristic_score"),
            numeric_evidence=dict(r["numeric_evidence"]),
            source_pdd_id=r.get("source_pdd_id"),
            cluster_id=r.get("cluster_id"),
            peer_consensus_score=r.get("peer_consensus_score"),
            approved_by=r.get("approved_by"),
            approved_at=r.get("approved_at"),
            applied_at=str(r["applied_at"]),
            supersedes=r.get("supersedes"),
        )
