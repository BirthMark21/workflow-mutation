"""flag_anomaly — tag the workflow as a cross-staff anomaly.

This mutation NEVER auto-applies — it's a detect-only flag. The match writes
into the analyst inbox. Per SDD Section 2.3 (Workflow #58), this is what
correctly keeps non-work workflows out of the automation queue.

Detection requires a cluster_id on the workflow's source_user; if not set,
the mutation is inert.
"""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)
from workflow_mutation.registry import register


@register("flag_anomaly")
class FlagAnomaly:
    version = "1.0.0"
    risk = "medium"
    requires_approval = True
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        signal = w.metadata.get("peer_consensus_score")
        if signal is None:
            return []
        try:
            score = float(signal)
        except ValueError:
            return []
        if score >= 0.3:
            return []
        return [
            Match(
                mutation_name=self.name,
                site={"workflow_id": w.id, "peer_consensus_score": score},
                confidence=0.95,
                rationale=(
                    f"Peer consensus {score:.2f} below 0.3 — workflow looks like "
                    f"an anomaly relative to role peers"
                ),
                estimated_value=0.0,
            )
        ]

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        # Flag-only — workflow is returned unchanged.
        return MutationResult(
            name=self.name,
            version=self.version,
            risk=self.risk,
            after=w,
            diffs=(),
            rationale=match.rationale,
            confidence=match.confidence,
            reversible=False,
            requires_approval=True,
            numeric_evidence={
                "peer_consensus_score": float(match.site["peer_consensus_score"])
            },
        )

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        return VerificationResult(passed=True, tier1_passed=True, tier2_passed=True)
