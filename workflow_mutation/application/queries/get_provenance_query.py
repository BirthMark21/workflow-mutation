from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class GetProvenanceQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    workflow_id: str
    limit: int = 1000
