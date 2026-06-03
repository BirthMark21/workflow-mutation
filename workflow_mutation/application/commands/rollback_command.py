from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class RollbackCommand(BaseModel):
    model_config = ConfigDict(frozen=True)

    provenance_entry_id: int
    reason: str = "manual rollback"
    actor: str = "system"
