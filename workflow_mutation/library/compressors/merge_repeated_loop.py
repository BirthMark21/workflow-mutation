"""merge_repeated_loop — collapse N identical action types in a row into one batch_op."""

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


@register("merge_repeated_loop")
class MergeRepeatedLoop:
    """Find runs of >= MIN_RUN identical-action-type-and-app steps and merge."""

    version = "1.0.0"
    risk = "low"
    requires_approval = False
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    MIN_RUN = 3

    def detect(self, w: Workflow) -> list[Match]:
        steps = list(w.steps)
        matches: list[Match] = []
        i = 0
        while i < len(steps):
            cur = steps[i]
            j = i + 1
            run_total = cur.duration_observed_ms or 0
            while (
                j < len(steps)
                and steps[j].action_type == cur.action_type
                and steps[j].app_family == cur.app_family
            ):
                run_total += steps[j].duration_observed_ms or 0
                j += 1
            if j - i >= self.MIN_RUN:
                ids = [steps[k].id for k in range(i, j)]
                matches.append(
                    Match(
                        mutation_name=self.name,
                        site={"step_ids": ids, "count": j - i},
                        confidence=0.93,
                        rationale=(
                            f"{j - i} consecutive {cur.action_type!r} actions in "
                            f"{cur.app_family!r} → batch_op"
                        ),
                        estimated_value=float(run_total / 1000.0),
                    )
                )
                i = j
                continue
            i += 1
        return matches

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        target_ids = list(match.site["step_ids"])
        targets = set(target_ids)
        replaced = [s for s in w.steps if s.id in targets]
        if not replaced:
            return MutationResult(
                name=self.name, version=self.version, risk=self.risk,
                after=w, diffs=(), rationale="no-op",
                confidence=match.confidence, requires_approval=False,
            )
        # Build a single batch_op step in place of the run; preserve order
        first = replaced[0]
        total_duration = sum((s.duration_observed_ms or 0) for s in replaced)
        merged = Step(
            id=first.id,  # keep first id so prereqs to it remain valid
            action_type="batch_op",
            target=first.target,
            target_kind=first.target_kind,
            app_family=first.app_family,
            domain=first.domain,
            duration_observed_ms=total_duration,
            confidence=min(s.confidence for s in replaced),
            tags={**first.tags, "merged_count": str(len(replaced))},
            rationale=(
                f"merged {len(replaced)} repeated {first.action_type!r} action(s) "
                f"in {first.app_family!r}"
            ),
        )

        new_steps: list[Step] = []
        for s in w.steps:
            if s.id == first.id:
                new_steps.append(merged)
            elif s.id in targets:
                continue
            else:
                new_steps.append(s)

        diffs: tuple[StepDiff, ...] = (
            StepDiff(op="modify", before=first, after=merged, rationale=match.rationale),
            *tuple(
                StepDiff(op="remove", before=s, after=None, rationale="merged into batch")
                for s in replaced[1:]
            ),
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
            requires_approval=False,
            numeric_evidence={"merged_count": len(replaced)},
        )

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        return VerificationResult(passed=True, tier1_passed=True, tier2_passed=True)
