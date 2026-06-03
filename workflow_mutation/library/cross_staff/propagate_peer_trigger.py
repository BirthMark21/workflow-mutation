"""propagate_peer_trigger — borrow a trigger from this workflow's cluster peers.

When the workflow has no trigger but its cluster's peers do (majority same cron),
adopt the consensus trigger. Tag-only Phase 1; full peer lookup Phase 2.
"""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.trigger import Trigger
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)
from workflow_mutation.registry import register


@register("propagate_peer_trigger")
class PropagatePeerTrigger:
    version = "1.0.0"
    risk = "medium"
    requires_approval = True
    incompatible_with: tuple[str, ...] = ("infer_trigger",)
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        if w.trigger is not None and w.trigger.kind != "manual":
            return []
        peer_cron = w.metadata.get("peer_consensus_cron")
        if not peer_cron:
            return []
        return [
            Match(
                mutation_name=self.name,
                site={"cron": peer_cron, "source": "peer_consensus"},
                confidence=0.7,
                rationale=f"Cluster peers run on {peer_cron}; adopt as workflow trigger",
                estimated_value=0.0,
            )
        ]

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        trigger = Trigger(
            kind="cron",
            expression=match.site["cron"],
            rationale=match.rationale,
        )
        return MutationResult(
            name=self.name,
            version=self.version,
            risk=self.risk,
            after=w.with_trigger(trigger),
            diffs=(),
            rationale=match.rationale,
            confidence=match.confidence,
            reversible=True,
            requires_approval=True,
        )

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        return VerificationResult(
            passed=tuple(s.id for s in before.steps) == tuple(s.id for s in after.steps),
            tier1_passed=True,
            tier2_passed=True,
        )
