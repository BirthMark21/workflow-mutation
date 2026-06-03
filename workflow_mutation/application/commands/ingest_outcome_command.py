from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class IngestOutcomeCommand(BaseModel):
    model_config = ConfigDict(frozen=True)

    mutation_run_id: str
    success: bool
    success_rate: float | None = None
    step_delta: int = 0
    raw_signal: dict[str, float | int | str] = Field(default_factory=dict)
