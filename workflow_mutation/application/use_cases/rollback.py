"""Rollback use case — reverse a previously-applied mutation.

Phase 1 implementation: marks the provenance row as `rolled_back` by appending
a *new* compensating row (the chain stays append-only). Phase 2 will rebuild
the workflow state up to that point and re-export.
"""

from __future__ import annotations

from dataclasses import dataclass

from workflow_mutation.application.commands.rollback_command import RollbackCommand
from workflow_mutation.application.ports.infrastructure.clock import Clock
from workflow_mutation.application.ports.infrastructure.id_generator import IdGenerator
from workflow_mutation.application.ports.repositories.provenance_repository import (
    ProvenanceRepository,
)
from workflow_mutation.domain.exceptions.rollback_impossible import RollbackImpossible


@dataclass(frozen=True)
class RollbackResult:
    target_provenance_id: int
    new_provenance_id: int


class Rollback:
    def __init__(
        self,
        *,
        provenance_repo: ProvenanceRepository,
        clock: Clock,
        id_gen: IdGenerator,
    ) -> None:
        self._repo = provenance_repo
        self._clock = clock
        self._id_gen = id_gen

    def execute(self, cmd: RollbackCommand) -> RollbackResult:
        target = self._repo.get(cmd.provenance_entry_id)
        if target is None:
            raise RollbackImpossible(
                f"provenance entry {cmd.provenance_entry_id} not found"
            )
        if target.status == "rolled_back":
            raise RollbackImpossible(
                f"provenance entry {cmd.provenance_entry_id} already rolled back"
            )
        new_id = self._repo.append(
            {
                "mutation_run_id": self._id_gen.new_run_id(),
                "workflow_id": target.workflow_id,
                "mutation_name": target.mutation_name,
                "mutation_version": target.mutation_version,
                "match_site": dict(target.match_site),
                "status": "rolled_back",
                "diff": [],
                "rationale": f"rollback of #{cmd.provenance_entry_id}: {cmd.reason}",
                "confidence_raw": None,
                "confidence_calibrated": None,
                "weight_at_apply": None,
                "tier1_passed": True,
                "tier2_passed": True,
                "tier2_failure_reasons": [],
                "heuristic_score": None,
                "numeric_evidence": {"rolled_back_by": cmd.actor},
                "source_pdd_id": None,
                "cluster_id": None,
                "peer_consensus_score": None,
                "approved_by": cmd.actor,
                "approved_at": self._clock.now_iso(),
                "supersedes": cmd.provenance_entry_id,
                "applied_at": self._clock.now_iso(),
            }
        )
        return RollbackResult(
            target_provenance_id=cmd.provenance_entry_id, new_provenance_id=new_id
        )
