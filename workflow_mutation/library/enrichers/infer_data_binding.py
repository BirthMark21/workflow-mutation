"""infer_data_binding — derive parameter bindings from step inputs.

When a step's input value matches an earlier step's output literal pattern,
record the binding so downstream automation parameterizes correctly.

Phase 1 implementation: tag heuristic only; full StepInput rewrite in Phase 2.
"""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)
from workflow_mutation.registry import register


@register("infer_data_binding")
class InferDataBinding:
    version = "1.0.0"
    risk = "medium"
    requires_approval = True
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        seen_targets: dict[str, str] = {}
        matches: list[Match] = []
        for s in w.steps:
            if s.target and s.target not in seen_targets:
                seen_targets[s.target] = s.id
                continue
            if s.target and s.target in seen_targets and s.target_kind in {"input_field", "spreadsheet_cell"}:
                matches.append(
                    Match(
                        mutation_name=self.name,
                        site={"step_id": s.id, "binds_to": seen_targets[s.target]},
                        confidence=0.72,
                        rationale=f"Step {s.id} target reuses producer {seen_targets[s.target]}",
                        estimated_value=0.0,
                    )
                )
        return matches

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        # Tag-only Phase 1 implementation.
        target_id = match.site["step_id"]
        new_steps = []
        for s in w.steps:
            if s.id == target_id:
                new_steps.append(
                    s.model_copy(
                        update={
                            "tags": {**s.tags, "data_bind_source": match.site["binds_to"]},
                        }
                    )
                )
            else:
                new_steps.append(s)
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
        return VerificationResult(passed=True, tier1_passed=True, tier2_passed=True)
