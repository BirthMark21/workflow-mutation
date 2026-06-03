"""RequiresApprovalSpec — risk level + policy requires human approval."""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.specifications.base import Specification
from workflow_mutation.domain.value_objects.policy import Policy
from workflow_mutation.domain.value_objects.risk_level import RiskLevel


class RequiresApprovalSpec(Specification):
    def __init__(self, *, risk: RiskLevel, policy: Policy) -> None:
        self._risk = risk
        self._policy = policy

    def is_satisfied_by(
        self, before: Workflow, after: Workflow
    ) -> bool:  # pragma: no cover
        return self.evaluate()

    def evaluate(self) -> bool:
        return self._policy.needs_approval(self._risk)
