from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class ListPendingApprovalsQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    tenant_id: str | None = None
    mutation_name: str | None = None
    limit: int = 200
