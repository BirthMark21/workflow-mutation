"""CanApplyMutationSpec — policy + risk + state allow this mutation."""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.specifications.base import Specification
from workflow_mutation.domain.value_objects.policy import Policy
from workflow_mutation.domain.value_objects.risk_level import RiskLevel


class CanApplyMutationSpec(Specification):
    """Independent of (before, after); checks (mutation_name, risk, policy)."""

    def __init__(
        self,
        *,
        mutation_name: str,
        risk: RiskLevel,
        policy: Policy,
    ) -> None:
        self._name = mutation_name
        self._risk = risk
        self._policy = policy

    def is_satisfied_by(
        self, before: Workflow, after: Workflow
    ) -> bool:  # pragma: no cover  (we use evaluate())
        return self.evaluate()

    def evaluate(self) -> bool:
        return self._policy.risk_allowed(self._risk) and self._policy.mutation_allowed(
            self._name
        )
