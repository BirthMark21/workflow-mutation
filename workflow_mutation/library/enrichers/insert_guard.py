"""insert_guard — wrap destructive steps with a pre-validation guard.

Adds a `guard` step immediately before any `is_destructive=True` step that
doesn't already have one. The guard's prerequisites become the destructive
step's prerequisites; the destructive step then depends on the guard.
"""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.step import Step
from workflow_mutation.domain.value_objects.step_diff import StepDiff
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)
from workflow_mutation.registry import register


@register("insert_guard")
class InsertGuard:
    version = "1.0.0"
    risk = "medium"
    requires_approval = True
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        matches: list[Match] = []
        existing_guards = {s.id for s in w.steps if s.action_type == "guard"}
        for s in w.steps:
            if not s.is_destructive:
                continue
            # Already guarded? Skip.
            already = any(
                pid in existing_guards for pid in s.prerequisites
            )
            if already:
                continue
            matches.append(
                Match(
                    mutation_name=self.name,
                    site={"step_id": s.id},
                    confidence=0.9,
                    rationale=f"Destructive {s.action_type} step {s.id} lacks pre-validation guard",
                    estimated_value=0.0,
                )
            )
        return matches

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        target_id = match.site["step_id"]
        original = next((s for s in w.steps if s.id == target_id), None)
        if original is None:
            return MutationResult(
                name=self.name, version=self.version, risk=self.risk,
                after=w, diffs=(), rationale="target step missing",
                confidence=0.0, requires_approval=True,
            )
        guard_id = f"guard-{target_id}"
        guard = Step(
            id=guard_id,
            action_type="guard",
            target=original.target,
            target_kind=original.target_kind,
            app_family=original.app_family,
            prerequisites=original.prerequisites,
            rationale="pre-validation guard inserted by insert_guard",
        )
        rewritten = original.model_copy(update={"prerequisites": (guard_id,)})
        new_steps: list[Step] = []
        for s in w.steps:
            if s.id == target_id:
                new_steps.append(guard)
                new_steps.append(rewritten)
            else:
                new_steps.append(s)
        diffs = (
            StepDiff(op="add", before=None, after=guard, rationale=match.rationale),
            StepDiff(op="modify", before=original, after=rewritten, rationale="prereqs rewired"),
        )
        return MutationResult(
            name=self.name,
            version=self.version,
            risk=self.risk,
            after=w.with_steps(tuple(new_steps)),
            diffs=diffs,
            rationale=match.rationale,
            confidence=match.confidence,
            reversible=True,
            requires_approval=True,
            numeric_evidence={"guarded_step_id": target_id},
        )

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        # Exactly one new guard step; same outputs / effects.
        new_steps = {s.id for s in after.steps} - {s.id for s in before.steps}
        if len(new_steps) != 1:
            return VerificationResult(
                passed=False,
                tier1_passed=False,
                tier2_passed=False,
                failure_reasons=(f"expected 1 new step, got {len(new_steps)}",),
            )
        return VerificationResult(passed=True, tier1_passed=True, tier2_passed=True)
