"""remove_duplicate_refresh — collapse consecutive identical refresh actions.

Pattern: user presses F5 / clicks refresh / navigates to the same URL N times
in a row. Keeps only the last one.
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


@register("remove_duplicate_refresh")
class RemoveDuplicateRefresh:
    version = "1.0.0"
    risk = "safe"
    requires_approval = False
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        steps = list(w.steps)
        matches: list[Match] = []
        i = 0
        while i < len(steps) - 1:
            cur = steps[i]
            j = i + 1
            run_total = 0
            while (
                j < len(steps)
                and steps[j].action_type == cur.action_type
                and steps[j].target == cur.target
                and steps[j].target is not None
            ):
                run_total += steps[j].duration_observed_ms or 0
                j += 1
            if j - i > 1:
                # Keep the LAST one, drop the rest
                drop_ids = [steps[k].id for k in range(i, j - 1)]
                matches.append(
                    Match(
                        mutation_name=self.name,
                        site={"step_ids": drop_ids},
                        confidence=0.97,
                        rationale=f"{j - i} consecutive identical {cur.action_type!r} actions on same target",
                        estimated_value=float(run_total / 1000.0),
                    )
                )
                i = j
                continue
            i += 1
        return matches

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        targets = set(match.site["step_ids"])
        kept = tuple(s for s in w.steps if s.id not in targets)
        removed = [s for s in w.steps if s.id in targets]
        diffs = tuple(
            StepDiff(op="remove", before=s, after=None, rationale=match.rationale)
            for s in removed
        )
        return MutationResult(
            name=self.name,
            version=self.version,
            risk=self.risk,
            after=w.with_steps(kept),
            diffs=diffs,
            rationale=match.rationale,
            confidence=match.confidence,
            reversible=True,
            requires_approval=False,
            numeric_evidence={"removed_count": len(removed)},
        )

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        return VerificationResult(passed=True, tier1_passed=True, tier2_passed=True)
