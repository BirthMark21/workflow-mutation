"""PlanDto — serializable plan + planned-item DTOs."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict


class PlannedItemDto(BaseModel):
    model_config = ConfigDict(frozen=True)

    mutation_name: str
    mutation_version: str
    risk: str
    score: float
    match_site: dict[str, Any]
    rationale: str
    confidence: float
    estimated_value: float


class PlanDto(BaseModel):
    model_config = ConfigDict(frozen=True)

    workflow_id: str
    policy_name: str
    items: tuple[PlannedItemDto, ...]
