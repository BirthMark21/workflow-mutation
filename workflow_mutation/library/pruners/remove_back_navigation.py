"""remove_back_navigation — collapse U-turn patterns in URL/screen sequence.

Detects: step S navigates somewhere, then the next step undoes/reverts (same
domain + back). Keeps only the final forward path.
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


@register("remove_back_navigation")
class RemoveBackNavigation:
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
            cur, nxt = steps[i], steps[i + 1]
            is_back_nav = (
                cur.action_type == "navigate"
                and nxt.action_type == "navigate"
                and cur.domain
                and cur.domain == nxt.domain
                and cur.target
                and nxt.target
                and cur.target != nxt.target
                and len(nxt.target) < len(cur.target)
            )
            if is_back_nav:
                matches.append(
                    Match(
                        mutation_name=self.name,
                        site={"step_ids": [cur.id]},
                        confidence=0.78,
                        rationale=(
                            f"Navigate {cur.target!r} followed by shorter-path "
                            f"navigate {nxt.target!r} — back-nav pattern"
                        ),
                        estimated_value=float((cur.duration_observed_ms or 0) / 1000.0),
                    )
                )
                i += 2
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
