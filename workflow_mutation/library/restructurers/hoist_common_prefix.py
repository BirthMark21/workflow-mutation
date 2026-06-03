"""hoist_common_prefix — tag a shared prefix shared by parallel paths.

When two or more paths share a common prefix, mark it so Gate 3 can hoist it
into a shared preamble.
"""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)
from workflow_mutation.primitives.graph import find_independent_paths
from workflow_mutation.registry import register


@register("hoist_common_prefix")
class HoistCommonPrefix:
    version = "1.0.0"
    risk = "medium"
    requires_approval = True
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        paths = find_independent_paths(w)
        if len(paths) < 2:
            return []
        # Find common prefix
        shortest = min(paths, key=len)
        common: list[str] = []
        for i, sid in enumerate(shortest):
            if all(len(p) > i and p[i] == sid for p in paths):
                common.append(sid)
            else:
                break
        if len(common) < 2:
            return []
        return [
            Match(
                mutation_name=self.name,
                site={"prefix_step_ids": common},
                confidence=0.7,
                rationale=f"{len(common)}-step prefix shared by {len(paths)} paths → hoist",
                estimated_value=0.0,
            )
        ]

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        prefix_ids = set(match.site["prefix_step_ids"])
        new_steps = []
        for s in w.steps:
            if s.id in prefix_ids:
                new_steps.append(
                    s.model_copy(update={"tags": {**s.tags, "hoisted_prefix": "true"}})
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
        return VerificationResult(
            passed=len(after.steps) == len(before.steps),
            tier1_passed=True,
            tier2_passed=True,
        )
