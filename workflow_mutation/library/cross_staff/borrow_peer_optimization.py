"""borrow_peer_optimization — apply a known-good optimization from a peer workflow.

Looks for metadata `peer_optimization_hint` (set upstream by the cluster
analyzer). Phase 1: tag-only.
"""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)
from workflow_mutation.registry import register


@register("borrow_peer_optimization")
class BorrowPeerOptimization:
    version = "1.0.0"
    risk = "medium"
    requires_approval = True
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        hint = w.metadata.get("peer_optimization_hint")
        if not hint:
            return []
        return [
            Match(
                mutation_name=self.name,
                site={"hint": hint},
                confidence=0.55,
                rationale=f"Peer optimization hint: {hint}",
                estimated_value=0.0,
            )
        ]

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        meta = dict(w.metadata)
        meta["borrowed_peer_optimization"] = match.site["hint"]
        return MutationResult(
            name=self.name,
            version=self.version,
            risk=self.risk,
            after=w.model_copy(update={"metadata": meta}),
            diffs=(),
            rationale=match.rationale,
            confidence=match.confidence,
            reversible=True,
            requires_approval=True,
        )

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        return VerificationResult(passed=True, tier1_passed=True, tier2_passed=True)
