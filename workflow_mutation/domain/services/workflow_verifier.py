"""WorkflowVerifier — generic tier 1 + tier 2 invariants over (before, after).

A stateless domain service. Pure functions. No I/O, no LLM, no clock.

Tier 1 (structural): DAG validity, prerequisites, edge endpoints, goal text
Tier 2 (semantic): output preservation, effect preservation, duration sanity
"""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)

DEFAULT_MAX_DURATION_DROP_PCT = 80.0
DEFAULT_CONFIDENCE_PROTECTION_THRESHOLD = 0.9


class WorkflowVerifier:
    """Stateless verifier service. Constructable for dependency injection."""

    def __init__(
        self,
        *,
        max_duration_drop_pct: float = DEFAULT_MAX_DURATION_DROP_PCT,
        confidence_protection_threshold: float = DEFAULT_CONFIDENCE_PROTECTION_THRESHOLD,
    ) -> None:
        self._max_duration_drop_pct = max_duration_drop_pct
        self._confidence_protection_threshold = confidence_protection_threshold

    def tier1(self, before: Workflow, after: Workflow) -> tuple[bool, list[str]]:
        reasons: list[str] = []

        if before.goal != after.goal:
            reasons.append(f"goal text changed: {before.goal!r} -> {after.goal!r}")

        if before.id != after.id:
            reasons.append(f"workflow id changed: {before.id} -> {after.id}")

        surviving_ids = {s.id for s in after.steps}
        for s in after.steps:
            for p in s.prerequisites:
                if p not in surviving_ids:
                    reasons.append(
                        f"step {s.id} references removed prerequisite {p}"
                    )

        for e in after.edges:
            if e.from_id not in surviving_ids:
                reasons.append(f"edge from_id {e.from_id} not in surviving steps")
            if e.to_id not in surviving_ids:
                reasons.append(f"edge to_id {e.to_id} not in surviving steps")

        for out_spec in after.output_spec:
            if out_spec.from_step_id not in surviving_ids:
                reasons.append(
                    f"output_spec {out_spec.name!r} references removed step "
                    f"{out_spec.from_step_id}"
                )

        return (len(reasons) == 0, reasons)

    def tier2(
        self, before: Workflow, after: Workflow
    ) -> tuple[bool, list[str], float]:
        reasons: list[str] = []

        # Duration sanity
        before_total = sum((s.duration_observed_ms or 0) for s in before.steps)
        after_total = sum((s.duration_observed_ms or 0) for s in after.steps)
        if before_total > 0:
            drop_pct = ((before_total - after_total) / before_total) * 100.0
            if drop_pct > self._max_duration_drop_pct:
                reasons.append(
                    f"total duration dropped {drop_pct:.1f}% > "
                    f"{self._max_duration_drop_pct:.0f}% "
                    f"({before_total}ms -> {after_total}ms)"
                )

        # Effect preservation
        before_effects = {(e.kind, e.target) for e in before.effect_set}
        after_effects = {(e.kind, e.target) for e in after.effect_set}
        missing_effects = before_effects - after_effects
        if missing_effects:
            reasons.append(
                f"effect_set lost {len(missing_effects)} effect(s): "
                f"{sorted(missing_effects)}"
            )

        # Output preservation
        before_outputs = {o.name for o in before.output_spec}
        after_outputs = {o.name for o in after.output_spec}
        lost_outputs = before_outputs - after_outputs
        if lost_outputs:
            reasons.append(
                f"output_spec lost {len(lost_outputs)} output(s): "
                f"{sorted(lost_outputs)}"
            )

        # Heuristic score
        score = 1.0
        if before_total > 0:
            retained_pct = max(
                0.0,
                100.0 - ((before_total - after_total) / before_total) * 100.0,
            )
            score *= retained_pct / 100.0
        if before_effects:
            retained_effects = len(after_effects & before_effects) / len(before_effects)
            score *= retained_effects
        score = max(0.0, min(1.0, score))

        return (len(reasons) == 0, reasons, score)

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        """Run both tiers and combine."""
        t1_passed, t1_reasons = self.tier1(before, after)
        t2_passed, t2_reasons, score = self.tier2(before, after)
        return VerificationResult(
            passed=t1_passed and t2_passed,
            tier1_passed=t1_passed,
            tier2_passed=t2_passed,
            failure_reasons=tuple(t1_reasons + t2_reasons),
            heuristic_score=score,
        )
