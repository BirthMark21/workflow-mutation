"""DomainEvent base — fact that happened in the domain.

Every event carries:
- event_id     — unique identifier (UUID)
- occurred_at  — ISO timestamp at emission
- aggregate_id — the aggregate the event pertains to (workflow_id, etc.)
- aggregate_type — string discriminator ("workflow", "mutation_run", ...)

Subclasses add their own payload fields. All events are immutable.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class DomainEvent(BaseModel):
    """Base class for all domain events.

    NOTE: event_id and occurred_at are NOT auto-generated here — they must be
    provided by the caller (use case), which obtains them from the IdGenerator
    and Clock ports. This keeps the domain pure (no clock / no UUID dependency).
    """

    model_config = ConfigDict(frozen=True)

    event_id: str
    occurred_at: str  # ISO-8601
    aggregate_id: str
    aggregate_type: str  # "workflow" | "mutation_run" | "approval_request"
