"""MutationResult — outcome of applying a Mutation at one Match site.

This is a value object representing a snapshot of (mutated_workflow + diff +
rationale + confidence). The contained Workflow is the post-mutation
aggregate; it's a new immutable instance, not a mutation of the input.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.risk_level import RiskLevel
from workflow_mutation.domain.value_objects.step_diff import StepDiff


class MutationResult(BaseModel):
    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    name: str
    version: str
    risk: RiskLevel
    after: Workflow
    diffs: tuple[StepDiff, ...]
    rationale: str
    confidence: float
    reversible: bool = True
    requires_approval: bool = False
    numeric_evidence: dict[str, Any] = Field(default_factory=dict)
