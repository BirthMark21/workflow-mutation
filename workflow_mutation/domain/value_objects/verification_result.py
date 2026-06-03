"""VerificationResult — outcome of running the WorkflowVerifier."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class VerificationResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    passed: bool
    tier1_passed: bool
    tier2_passed: bool
    failure_reasons: tuple[str, ...] = ()
    heuristic_score: float = Field(default=1.0, ge=0.0, le=1.0)
