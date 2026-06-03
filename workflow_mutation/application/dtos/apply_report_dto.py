"""ApplyReportDto — outcome of executing a plan."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict


class AppliedItemDto(BaseModel):
    model_config = ConfigDict(frozen=True)

    mutation_name: str
    mutation_version: str
    match_site: dict[str, Any]
    status: str  # "applied" | "verified_failed" | "pending_approval" | "rejected"
    diffs_count: int
    rationale: str
    confidence: float
    tier1_passed: bool
    tier2_passed: bool
    tier2_failure_reasons: tuple[str, ...] = ()
    heuristic_score: float = 1.0
    numeric_evidence: dict[str, Any] = {}
    steps_before: int = 0
    steps_after: int = 0


class ApplyReportDto(BaseModel):
    model_config = ConfigDict(frozen=True)

    workflow_id: str
    items: tuple[AppliedItemDto, ...]
