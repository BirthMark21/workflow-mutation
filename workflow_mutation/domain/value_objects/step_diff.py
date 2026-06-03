"""StepDiff — one unit of structural change produced by a mutation."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from workflow_mutation.domain.value_objects.step import Step

StepDiffOp = Literal["add", "remove", "modify"]


class StepDiff(BaseModel):
    model_config = ConfigDict(frozen=True)

    op: StepDiffOp
    before: Step | None = None
    after: Step | None = None
    rationale: str
