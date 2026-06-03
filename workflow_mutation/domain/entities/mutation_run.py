"""MutationRun entity — one pass of detect → apply → persist for one workflow.

Identity: MutationRunId. Lifetime: created → plan-built → applied → persisted.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from workflow_mutation.domain.value_objects.ids import MutationRunId, WorkflowId

MutationRunStatus = Literal[
    "created",
    "plan_built",
    "applying",
    "applied",
    "rolled_back",
    "failed",
    "pending_approval",
]


class MutationRun(BaseModel):
    """A single mutation pass over one workflow."""

    model_config = ConfigDict(frozen=True)

    id: MutationRunId
    workflow_id: WorkflowId
    policy_name: str
    status: MutationRunStatus = "created"
    started_at: str
    finished_at: str | None = None
    applied_mutation_names: tuple[str, ...] = ()
    provenance_ids: tuple[int, ...] = ()
    failure_reason: str | None = None
    tenant_id: str | None = None
    lineage_id: str | None = None
    metadata: dict[str, str] = Field(default_factory=dict)

    def with_status(self, status: MutationRunStatus) -> MutationRun:
        return self.model_copy(update={"status": status})

    def with_applied(self, name: str, provenance_id: int) -> MutationRun:
        return self.model_copy(
            update={
                "applied_mutation_names": (*self.applied_mutation_names, name),
                "provenance_ids": (*self.provenance_ids, provenance_id),
            }
        )

    def with_finished(self, *, at: str, status: MutationRunStatus) -> MutationRun:
        return self.model_copy(update={"finished_at": at, "status": status})
