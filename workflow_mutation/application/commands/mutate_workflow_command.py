"""MutateWorkflowCommand — write intent: apply mutation plan to a workflow."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class MutateWorkflowCommand(BaseModel):
    """Apply the mutation plan to one workflow under one policy.

    The use case loads the workflow, plans mutations, applies them with
    verifier integration, and persists provenance.
    """

    model_config = ConfigDict(frozen=True)

    workflow_id: str
    policy_name: str = "safe_only"
    dry_run: bool = False
    tenant_id: str | None = None
