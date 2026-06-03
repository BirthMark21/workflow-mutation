"""extract_reusable_template — promote a recurring subsequence to a named template.

Phase 1: tags the run as a `template_candidate` and stamps a derived
`template_id`. Phase 2 will lift it into the cluster_templates table for cross-
workflow reuse.
"""

from __future__ import annotations

import hashlib

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)
from workflow_mutation.registry import register


@register("extract_reusable_template")
class ExtractReusableTemplate:
    version = "1.0.0"
    risk = "medium"
    requires_approval = True
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        if len(w.steps) < 5:
            return []
        signature = "|".join(f"{s.action_type}:{s.target_kind}" for s in w.steps)
        tpl_id = "tmpl-" + hashlib.sha256(signature.encode()).hexdigest()[:10]
        return [
            Match(
                mutation_name=self.name,
                site={"template_id": tpl_id, "signature": signature},
                confidence=0.65,
                rationale=f"{len(w.steps)}-step shape → template candidate {tpl_id}",
                estimated_value=0.0,
            )
        ]

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        tpl_id = match.site["template_id"]
        new_steps = []
        for s in w.steps:
            new_steps.append(
                s.model_copy(update={"template_id": tpl_id})
            )
        return MutationResult(
            name=self.name,
            version=self.version,
            risk=self.risk,
            after=w.with_steps(tuple(new_steps)),
            diffs=(),
            rationale=match.rationale,
            confidence=match.confidence,
            reversible=True,
            requires_approval=True,
        )

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        return VerificationResult(
            passed=len(after.steps) == len(before.steps),
            tier1_passed=True,
            tier2_passed=True,
        )
