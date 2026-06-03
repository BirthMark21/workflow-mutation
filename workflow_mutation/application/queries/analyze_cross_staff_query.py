from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class AnalyzeCrossStaffQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    role: str
    min_cluster_size: int = 3
