"""remove_dead_end_click — drop click steps that caused no state change."""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.step_diff import StepDiff
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)
from workflow_mutation.registry import register


@register("remove_dead_end_click")
class RemoveDeadEndClick:
    """Drop click steps whose caused_state_change=False."""

    version = "1.0.0"
    risk = "safe"
    requires_approval = False
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        matches: list[Match] = []
        for s in w.steps:
            if s.action_type != "click" or s.caused_state_change:
                continue
            # Skip steps that are prerequisites of any surviving step
            referenced = any(s.id in other.prerequisites for other in w.steps if other.id != s.id)
            if referenced:
                continue
            matches.append(
                Match(
                    mutation_name=self.name,
                    site={"step_ids": [s.id]},
                    confidence=0.92,
                    rationale=f"Click step {s.id} caused no state change",
                    estimated_value=float((s.duration_observed_ms or 0) / 1000.0),
                )
            )
        return matches

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        targets = set(match.site["step_ids"])
        kept = tuple(s for s in w.steps if s.id not in targets)
        removed = [s for s in w.steps if s.id in targets]
        diffs = tuple(
            StepDiff(op="remove", before=s, after=None, rationale=match.rationale)
            for s in removed
        )
        after = w.with_steps(kept)
        return MutationResult(
            name=self.name,
            version=self.version,
            risk=self.risk,
            after=after,
            diffs=diffs,
            rationale=match.rationale,
            confidence=match.confidence,
            reversible=True,
            requires_approval=False,
            numeric_evidence={"removed_count": len(removed)},
        )

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        before_ids = {s.id for s in before.steps}
        after_ids = {s.id for s in after.steps}
        removed_ids = before_ids - after_ids
        violations: list[str] = []
        for s in before.steps:
            if s.id not in removed_ids:
                continue
            if s.action_type != "click":
                violations.append(f"removed step {s.id} was not a click")
            if s.caused_state_change:
                violations.append(f"removed step {s.id} did cause state change")
        passed = len(violations) == 0
        return VerificationResult(
            passed=passed,
            tier1_passed=passed,
            tier2_passed=passed,
            failure_reasons=tuple(violations),
            heuristic_score=1.0 if passed else 0.0,
        )
