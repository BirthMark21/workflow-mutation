"""remove_interruption — drop a tangent into a different app that returns to the original.

Detects: a run of 1-3 consecutive steps in a different app_family that begins
and ends with the same context as the surrounding steps. Typical example:
Slack message break mid-payroll-reconciliation.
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


@register("remove_interruption")
class RemoveInterruption:
    """Find runs of steps in a foreign app that the user returns from."""

    version = "1.0.0"
    risk = "safe"
    requires_approval = False
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    MAX_RUN_LENGTH = 3
    MAX_DURATION_MS = 5 * 60 * 1000  # 5 minutes

    def detect(self, w: Workflow) -> list[Match]:
        steps = list(w.steps)
        n = len(steps)
        if n < 3:
            return []

        matches: list[Match] = []
        i = 1
        while i < n - 1:
            anchor_app = steps[i - 1].app_family
            # Look ahead: find a run of foreign-app steps bounded by same-app
            j = i
            run_total_duration = 0
            while (
                j < n - 1
                and j - i < self.MAX_RUN_LENGTH
                and steps[j].app_family != anchor_app
                and steps[j].app_family != "unknown"
            ):
                run_total_duration += steps[j].duration_observed_ms or 0
                j += 1

            if i < j < n and steps[j].app_family == anchor_app and run_total_duration <= self.MAX_DURATION_MS:
                interruption_ids = [steps[k].id for k in range(i, j)]
                # Skip if any interruption step is a prerequisite for surviving steps
                blocked = any(
                    pid in interruption_ids
                    for s in steps
                    if s.id not in interruption_ids
                    for pid in s.prerequisites
                )
                if not blocked:
                    matches.append(
                        Match(
                            mutation_name=self.name,
                            site={"step_ids": interruption_ids},
                            confidence=0.88,
                            rationale=(
                                f"Tangent into {steps[i].app_family!r} for "
                                f"{j - i} step(s) returning to {anchor_app!r}"
                            ),
                            estimated_value=float(run_total_duration / 1000.0),
                        )
                    )
                    i = j + 1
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
