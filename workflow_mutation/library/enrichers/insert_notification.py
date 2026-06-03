"""insert_notification — append a notify step after destructive operations.

Many ChipChip workflows end with a destructive submit but don't notify the
team. We tail a notify step where one was clearly missing.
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


@register("insert_notification")
class InsertNotification:
    version = "1.0.0"
    risk = "medium"
    requires_approval = True
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        if not w.steps:
            return []
        last = w.steps[-1]
        if last.action_type == "notify":
            return []
        if not last.is_destructive:
            return []
        return [
            Match(
                mutation_name=self.name,
                site={"after_step_id": last.id},
                confidence=0.7,
                rationale=f"Terminal destructive step {last.id} has no notify follow-up",
                estimated_value=0.0,
            )
        ]

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        after_id = match.site["after_step_id"]
        notify = Step(
            id=f"notify-{after_id}",
            action_type="notify",
            target_kind="api_endpoint",
            app_family="chat",
            prerequisites=(after_id,),
            rationale="auto-inserted post-destructive notification",
        )
        new_steps = (*w.steps, notify)
        diffs = (
            StepDiff(op="add", before=None, after=notify, rationale=match.rationale),
        )
        return MutationResult(
            name=self.name,
            version=self.version,
            risk=self.risk,
            after=w.with_steps(new_steps),
            diffs=diffs,
            rationale=match.rationale,
            confidence=match.confidence,
            reversible=True,
            requires_approval=True,
        )

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        return VerificationResult(
            passed=len(after.steps) == len(before.steps) + 1,
            tier1_passed=True,
            tier2_passed=True,
        )
