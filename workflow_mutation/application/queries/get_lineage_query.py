from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class GetLineageQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    workflow_id: str
