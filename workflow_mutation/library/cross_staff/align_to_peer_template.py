"""align_to_peer_template — tag workflow as fitting a peer template.

Phase 1: writes `template_id` metadata. Phase 2 can re-order / shape the
workflow to match the template's canonical form.
"""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)
from workflow_mutation.registry import register


@register("align_to_peer_template")
class AlignToPeerTemplate:
    version = "1.0.0"
    risk = "medium"
    requires_approval = True
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        peer_tpl = w.metadata.get("peer_template_id")
        if not peer_tpl:
            return []
        if w.metadata.get("template_id") == peer_tpl:
            return []
        return [
            Match(
                mutation_name=self.name,
                site={"template_id": peer_tpl},
                confidence=0.6,
                rationale=f"Workflow fits peer template {peer_tpl}",
                estimated_value=0.0,
            )
        ]

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        meta = dict(w.metadata)
        meta["template_id"] = match.site["template_id"]
        after = w.model_copy(update={"metadata": meta})
        return MutationResult(
            name=self.name,
            version=self.version,
            risk=self.risk,
            after=after,
            diffs=(),
            rationale=match.rationale,
            confidence=match.confidence,
            reversible=True,
            requires_approval=True,
        )

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        return VerificationResult(passed=True, tier1_passed=True, tier2_passed=True)
