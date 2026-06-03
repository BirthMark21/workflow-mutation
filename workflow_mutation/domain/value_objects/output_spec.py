"""OutputSpec — a declared output the workflow produces.

Verifier tier-2 enforces: every OutputSpec must be producible from a
surviving step after any mutation.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class OutputSpec(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    type: str
    from_step_id: str
