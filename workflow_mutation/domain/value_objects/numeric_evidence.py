"""NumericEvidence — the actual measurements that drove a Match.

Stored alongside provenance for audit ("how did the detector arrive at 0.94
confidence?"). Format: free-form dict of named scalars.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class NumericEvidence(BaseModel):
    model_config = ConfigDict(frozen=True)

    data: dict[str, Any] = Field(default_factory=dict)
