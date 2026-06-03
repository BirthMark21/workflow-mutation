"""PlanMutationsCommand — read-style intent: build a plan, don't apply."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class PlanMutationsCommand(BaseModel):
    """Build a mutation plan for a workflow under a policy. No writes."""

    model_config = ConfigDict(frozen=True)

    workflow_id: str
    policy_name: str = "safe_only"
