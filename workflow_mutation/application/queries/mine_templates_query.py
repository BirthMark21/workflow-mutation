from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class MineTemplatesQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    scope: str = "all"
    role: str | None = None
    min_support: int = 3
    since: str | None = None
