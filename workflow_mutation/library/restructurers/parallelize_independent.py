"""parallelize_independent — tag independent step chains for parallel execution.

Uses `find_independent_paths` to detect chains with no shared dependencies.
Tags each such chain with `parallel_group_id` so downstream Gate 3 can build
concurrent execution. Doesn't modify the DAG topology — purely metadata.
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


@register("parallelize_independent")
class ParallelizeIndependent:
    version = "1.0.0"
    risk = "medium"
    requires_approval = True
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        paths = find_independent_paths(w)
        if len(paths) < 2:
            return []
        return [
            Match(
                mutation_name=self.name,
                site={"paths": [list(p) for p in paths]},
                confidence=0.75,
                rationale=f"{len(paths)} independent chains found → tag for parallel exec",
                estimated_value=0.0,
            )
        ]

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        paths = match.site["paths"]
        path_lookup: dict[str, str] = {}
        for idx, p in enumerate(paths):
            tag = f"pg-{idx}"
            for sid in p:
                path_lookup[sid] = tag
        new_steps = []
        for s in w.steps:
            tag = path_lookup.get(s.id)
            if tag is None:
                new_steps.append(s)
            else:
                new_steps.append(
                    s.model_copy(update={"tags": {**s.tags, "parallel_group_id": tag}})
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
            numeric_evidence={"parallel_groups": float(len(paths))},
        )

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        return VerificationResult(
            passed=len(after.steps) == len(before.steps),
            tier1_passed=True,
            tier2_passed=True,
        )
