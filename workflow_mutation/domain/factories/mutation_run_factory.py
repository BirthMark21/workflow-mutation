"""MutationRunFactory — creates a fresh MutationRun with a generated ID + timestamp."""

from __future__ import annotations

from workflow_mutation.domain.entities.mutation_run import MutationRun
from workflow_mutation.domain.value_objects.ids import MutationRunId, WorkflowId


class MutationRunFactory:
    @staticmethod
    def new(
        *,
        mutation_run_id: str,
        workflow_id: str,
        policy_name: str,
        started_at: str,
        tenant_id: str | None = None,
        lineage_id: str | None = None,
    ) -> MutationRun:
        return MutationRun(
            id=MutationRunId(mutation_run_id),
            workflow_id=WorkflowId(workflow_id),
            policy_name=policy_name,
            started_at=started_at,
            tenant_id=tenant_id,
            lineage_id=lineage_id,
        )
