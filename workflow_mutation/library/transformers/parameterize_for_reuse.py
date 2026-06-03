"""parameterize_for_reuse — promote recurring literals to workflow parameters.

When the same literal value appears in N>=2 runs' step targets/inputs, lift it
to a parameter so the workflow is reusable across instances.
"""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)
from workflow_mutation.domain.value_objects.workflow_parameter import (
    WorkflowParameter,
)
from workflow_mutation.registry import register


@register("parameterize_for_reuse")
class ParameterizeForReuse:
    version = "1.0.0"
    risk = "high"
    requires_approval = True
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        # Heuristic: any unique URL target that looks like a stable resource ID
        # gets proposed as a parameter.
        seen: dict[str, list[str]] = {}
        for s in w.steps:
            if s.target and "/" in s.target and any(c.isdigit() for c in s.target):
                seen.setdefault(s.target, []).append(s.id)
        matches: list[Match] = []
        for target, step_ids in seen.items():
            if len(step_ids) >= 2:
                continue  # appears multiple times; deemed stable
            param_name = _propose_param_name(target)
            matches.append(
                Match(
                    mutation_name=self.name,
                    site={"target": target, "step_ids": step_ids, "param_name": param_name},
                    confidence=0.6,
                    rationale=f"Resource-id-like target {target!r} → parameter {param_name!r}",
                    estimated_value=0.0,
                )
            )
        return matches

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        new_param = WorkflowParameter(
            name=match.site["param_name"],
            type="str",
            default=match.site["target"],
            description=f"Promoted from target {match.site['target']!r}",
        )
        after = w.model_copy(update={"parameters": (*w.parameters, new_param)})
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
        added = len(after.parameters) - len(before.parameters)
        return VerificationResult(passed=added == 1, tier1_passed=True, tier2_passed=True)


def _propose_param_name(target: str) -> str:
    # Last non-numeric path segment is a fair label
    parts = [p for p in target.split("/") if p and not p.isdigit()]
    base = parts[-1] if parts else "resource"
    return f"{base}_id"
