"""Match — a site within a workflow where a mutation could apply.

Produced by Mutation.detect(). Consumed by Mutation.apply(). The `site` field
is mutation-specific JSON (typically `{"step_ids": [...]}`) describing where
the mutation will operate.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict


class Match(BaseModel):
    model_config = ConfigDict(frozen=True)

    mutation_name: str
    site: dict[str, Any]
    confidence: float  # 0.0..1.0 raw detector confidence
    rationale: str
    estimated_value: float = 0.0  # seconds saved, steps removed, etc.
