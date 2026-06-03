from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from workflow_mutation.domain.services.plan_builder import Plan


class ApplyPlanCommand(BaseModel):
    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    workflow_id: str
    plan: Plan
    policy_name: str = "safe_only"
    dry_run: bool = False
    tenant_id: str | None = None
