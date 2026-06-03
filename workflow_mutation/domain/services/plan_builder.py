"""PlanBuilder domain service — builds a deterministic mutation plan.

Given a Workflow + Policy + registered mutations, returns the ordered list of
(mutation_name, match) pairs that this policy permits.
"""

from __future__ import annotations

from dataclasses import dataclass

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.specifications.can_apply_mutation import (
    CanApplyMutationSpec,
)
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.policy import Policy


@dataclass(frozen=True)
class PlanItem:
    mutation_name: str
    risk: str
    confidence: float
    estimated_value: float
    rationale: str
    match: Match


@dataclass(frozen=True)
class Plan:
    workflow_id: str
    items: tuple[PlanItem, ...]

    @property
    def score_total(self) -> float:
        return sum(item.confidence * item.estimated_value for item in self.items)


class PlanBuilder:
    """Stateless service. The registry is injected via `mutations` arg."""

    def build(
        self,
        *,
        workflow: Workflow,
        policy: Policy,
        mutations: list[type],
    ) -> Plan:
        items: list[PlanItem] = []
        for cls in mutations:
            name: str = getattr(cls, "name", cls.__name__)
            risk: str = getattr(cls, "risk", "safe")
            spec = CanApplyMutationSpec(
                mutation_name=name, risk=risk, policy=policy  # type: ignore[arg-type]
            )
            if not spec.evaluate():
                continue
            try:
                instance = cls()
                for m in instance.detect(workflow):
                    if m.confidence < policy.min_calibrated_confidence:
                        continue
                    items.append(
                        PlanItem(
                            mutation_name=name,
                            risk=risk,
                            confidence=m.confidence,
                            estimated_value=m.estimated_value,
                            rationale=m.rationale,
                            match=m,
                        )
                    )
            except Exception:
                continue
        # Deterministic ordering: highest confidence × value, ties by name
        items.sort(
            key=lambda i: (-(i.confidence * i.estimated_value), i.mutation_name)
        )
        return Plan(workflow_id=workflow.id, items=tuple(items))
