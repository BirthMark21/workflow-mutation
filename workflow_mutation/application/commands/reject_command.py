from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class RejectCommand(BaseModel):
    model_config = ConfigDict(frozen=True)

    approval_request_id: str
    rejected_by: str
    reason: str
