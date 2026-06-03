from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class VerifyChainQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    since_id: int | None = None
