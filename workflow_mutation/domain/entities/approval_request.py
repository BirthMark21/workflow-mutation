"""ApprovalRequest entity — one pending human-approval ticket.

Identity: ApprovalRequestId. Lifetime: pending → granted | rejected | expired.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from workflow_mutation.domain.value_objects.ids import (
    ApprovalRequestId,
    MutationRunId,
    WorkflowId,
)
from workflow_mutation.domain.value_objects.risk_level import RiskLevel

ApprovalState = Literal["pending", "granted", "rejected", "expired"]


class ApprovalRequest(BaseModel):
    """A pending approval for a medium/high-risk mutation."""

    model_config = ConfigDict(frozen=True)

    id: ApprovalRequestId
    workflow_id: WorkflowId
    mutation_run_id: MutationRunId
    mutation_name: str
    mutation_version: str
    risk: RiskLevel
    diff_summary: str
    numeric_evidence: dict[str, float | int | str] = Field(default_factory=dict)
    rationale: str
    state: ApprovalState = "pending"
    requested_at: str
    decided_at: str | None = None
    decided_by: str | None = None
    decision_comment: str | None = None
    expires_at: str | None = None
    tenant_id: str | None = None

    def grant(self, *, by: str, at: str, comment: str | None = None) -> ApprovalRequest:
        return self.model_copy(
            update={
                "state": "granted",
                "decided_by": by,
                "decided_at": at,
                "decision_comment": comment,
            }
        )

    def reject(self, *, by: str, at: str, comment: str) -> ApprovalRequest:
        return self.model_copy(
            update={
                "state": "rejected",
                "decided_by": by,
                "decided_at": at,
                "decision_comment": comment,
            }
        )

    def expire(self, *, at: str) -> ApprovalRequest:
        return self.model_copy(update={"state": "expired", "decided_at": at})
