"""ProvenanceRepository port — append-only hash-chained mutation audit log.

Implementations MUST maintain:
- Append-only: no UPDATE / DELETE of existing rows
- Hash chain: row_hash = sha256(canonical(content) || prev_hash)
- verify_chain() returns (True, []) for an untampered log

Adapters:
- infrastructure.persistence.sqlite.SqliteProvenanceRepository
- infrastructure.persistence.memory.InMemoryProvenanceRepository
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable


@dataclass(frozen=True)
class ProvenanceEntry:
    """One row in the provenance log (DTO)."""

    id: int
    prev_hash: str
    row_hash: str
    mutation_run_id: str
    workflow_id: str
    mutation_name: str
    mutation_version: str
    match_site: dict[str, Any]
    status: str
    diff: list[dict[str, Any]]
    rationale: str
    confidence_raw: float | None
    confidence_calibrated: float | None
    weight_at_apply: float | None
    tier1_passed: bool
    tier2_passed: bool
    tier2_failure_reasons: list[str]
    heuristic_score: float | None
    numeric_evidence: dict[str, Any]
    source_pdd_id: str | None
    cluster_id: str | None
    peer_consensus_score: float | None
    approved_by: str | None
    approved_at: str | None
    applied_at: str
    supersedes: int | None


@runtime_checkable
class ProvenanceRepository(Protocol):
    def append(self, entry: dict[str, Any]) -> int:
        """Append one provenance row; returns the new row's id."""
        ...

    def get(self, entry_id: int) -> ProvenanceEntry | None:
        """Fetch one entry by id."""
        ...

    def list_for_workflow(self, workflow_id: str) -> list[ProvenanceEntry]:
        """All entries for one workflow, ordered by id ascending."""
        ...

    def verify_chain(self) -> tuple[bool, list[int]]:
        """Verify the hash chain. Returns (ok, list_of_bad_row_ids)."""
        ...
