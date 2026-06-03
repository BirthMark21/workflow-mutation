from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class ApproveCommand(BaseModel):
    model_config = ConfigDict(frozen=True)

    approval_request_id: str
    approved_by: str
    comment: str | None = None
