"""infer_trigger — derive a cron trigger from observed run cadence.

Looks at the workflow's metadata `workflow_occurrence_dates` (comma-separated
YYYY-MM-DD or ISO timestamps) and emits a cron expression when a clean
cadence is found. Fully deterministic; no LLM.
"""

from __future__ import annotations

from datetime import datetime

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.trigger import Trigger
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)
from workflow_mutation.primitives.statistical import detect_cadence
from workflow_mutation.registry import register

_CADENCE_TO_CRON = {
    "daily": "0 9 * * *",
    "weekday": "0 9 * * 1-5",
    "weekly": "0 9 * * 1",
    "monthly": "0 9 1 * *",
    "quarterly": "0 9 1 1,4,7,10 *",
}


@register("infer_trigger")
class InferTrigger:
    version = "1.0.0"
    risk = "medium"
    requires_approval = True
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def _parse_dates(self, s: str) -> list[datetime]:
        out: list[datetime] = []
        for token in s.split(","):
            token = token.strip()
            if not token:
                continue
            for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S%z"):
                try:
                    out.append(datetime.strptime(token, fmt))
                    break
                except ValueError:
                    continue
        return out

    def detect(self, w: Workflow) -> list[Match]:
        if w.trigger is not None and w.trigger.kind != "manual":
            return []
        dates_csv = w.metadata.get("workflow_occurrence_dates", "")
        dates = self._parse_dates(dates_csv)
        if len(dates) < 4:
            return []
        cadence = detect_cadence(dates)
        if cadence is None or cadence not in _CADENCE_TO_CRON:
            return []
        return [
            Match(
                mutation_name=self.name,
                site={
                    "cron": _CADENCE_TO_CRON[cadence],
                    "cadence": cadence,
                    "n_observations": len(dates),
                },
                confidence=0.85,
                rationale=f"{cadence} cadence inferred from {len(dates)} runs",
                estimated_value=0.0,
            )
        ]

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        trigger = Trigger(
            kind="cron",
            expression=match.site["cron"],
            rationale=match.rationale,
        )
        after = w.with_trigger(trigger)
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
            numeric_evidence={"observations": float(match.site["n_observations"])},
        )

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        same_steps = tuple(s.id for s in before.steps) == tuple(
            s.id for s in after.steps
        )
        return VerificationResult(
            passed=same_steps,
            tier1_passed=same_steps,
            tier2_passed=same_steps,
            failure_reasons=() if same_steps else ("steps changed during enrich",),
        )
