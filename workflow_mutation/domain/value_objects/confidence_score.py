"""ConfidenceScore — pair of raw + calibrated confidence values for a Match.

Raw is what the detector produced. Calibrated is after isotonic regression
against historical outcomes. The planner ranks by calibrated.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ConfidenceScore(BaseModel):
    model_config = ConfigDict(frozen=True)

    raw: float = Field(ge=0.0, le=1.0)
    calibrated: float | None = Field(default=None, ge=0.0, le=1.0)

    @property
    def effective(self) -> float:
        """Calibrated when available, else raw."""
        return self.calibrated if self.calibrated is not None else self.raw
