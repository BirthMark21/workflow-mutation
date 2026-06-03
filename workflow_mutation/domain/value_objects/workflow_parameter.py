"""WorkflowParameter — a named input to the workflow extracted from observed runs."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class WorkflowParameter(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    type: str
    default: str | int | float | bool | None = None
    description: str | None = None
    observed_values: tuple[str, ...] = ()
