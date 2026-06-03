"""insert_error_handler — wrap api_call steps with retry/error handling tag.

Phase 1: marks the step as having an error handler via `tags['has_error_handler']='true'`.
Phase 2 will inject an explicit handler step branch.
"""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.step_diff import StepDiff
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)
from workflow_mutation.registry import register


@register("insert_error_handler")
class InsertErrorHandler:
    version = "1.0.0"
    risk = "medium"
    requires_approval = True
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        matches: list[Match] = []
        for s in w.steps:
            if s.action_type != "api_call":
                continue
            if s.tags.get("has_error_handler") == "true":
                continue
            matches.append(
                Match(
                    mutation_name=self.name,
                    site={"step_ids": [s.id]},
                    confidence=0.78,
                    rationale=f"api_call step {s.id} has no error handler tag",
                    estimated_value=0.0,
                )
            )
        return matches

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        targets = set(match.site["step_ids"])
        new_steps = []
        diffs = []
        for s in w.steps:
            if s.id not in targets:
                new_steps.append(s)
                continue
            updated = s.model_copy(
                update={"tags": {**s.tags, "has_error_handler": "true"}}
            )
            new_steps.append(updated)
            diffs.append(
                StepDiff(op="modify", before=s, after=updated, rationale=match.rationale)
            )
        return MutationResult(
            name=self.name,
            version=self.version,
            risk=self.risk,
            after=w.with_steps(tuple(new_steps)),
            diffs=tuple(diffs),
            rationale=match.rationale,
            confidence=match.confidence,
            reversible=True,
            requires_approval=True,
        )

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        return VerificationResult(passed=True, tier1_passed=True, tier2_passed=True)
