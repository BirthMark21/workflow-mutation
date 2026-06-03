"""remove_idle_gap — drop steps marked as preceded by idle.

Safest pruner: removes ONLY steps with `preceded_by_idle=True` that have no
downstream dependencies. Other steps' references to the removed steps would
break tier-1 verification, so the verifier catches misfires automatically.
"""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.step_diff import StepDiff
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)
from workflow_mutation.primitives.sequence import find_runs
from workflow_mutation.registry import register


@register("remove_idle_gap")
class RemoveIdleGap:
    """Detect and remove contiguous runs of idle-prefixed steps."""

    version = "1.0.0"
    risk = "safe"
    requires_approval = False
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        steps_list = list(w.steps)
        runs = find_runs(steps_list, predicate=lambda s: s.preceded_by_idle)
        matches: list[Match] = []
        surviving_ids = {s.id for s in steps_list}
        for start, end in runs:
            target_ids = [steps_list[i].id for i in range(start, end)]
            # Only propose removal if no surviving step references these
            blocked = any(
                pid in target_ids
                for s in steps_list
                for pid in s.prerequisites
                if s.id not in target_ids and s.id in surviving_ids
            )
            if blocked:
                continue
            matches.append(
                Match(
                    mutation_name=self.name,
                    site={"step_ids": target_ids},
                    confidence=0.95,
                    rationale=f"Run of {len(target_ids)} idle-prefixed step(s)",
                    estimated_value=float(
                        sum((steps_list[i].duration_observed_ms or 0) for i in range(start, end))
                        / 1000.0
                    ),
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
        # Mutation-specific check: only idle steps should have been removed.
        before_ids = {s.id for s in before.steps}
        after_ids = {s.id for s in after.steps}
        removed_ids = before_ids - after_ids
        violations: list[str] = []
        for s in before.steps:
            if s.id in removed_ids and not s.preceded_by_idle:
                violations.append(
                    f"removed step {s.id} was not preceded by idle (mutation invariant)"
                )
        passed = len(violations) == 0
        return VerificationResult(
            passed=passed,
            tier1_passed=passed,
            tier2_passed=passed,
            failure_reasons=tuple(violations),
            heuristic_score=1.0 if passed else 0.0,
        )
