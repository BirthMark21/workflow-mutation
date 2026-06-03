"""EventBus port — dispatch domain events to handlers.

Implementations:
- infrastructure.messaging.in_memory_event_bus.InMemoryEventBus — synchronous,
  for dev + tests
- infrastructure.messaging.persistent_event_bus.PersistentEventBus — outbox
  pattern (future)
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol, runtime_checkable

from workflow_mutation.domain.events.base import DomainEvent

EventHandler = Callable[[DomainEvent], None]


@runtime_checkable
class EventBus(Protocol):
    def publish(self, event: DomainEvent) -> None:
        """Dispatch one event to all subscribers."""
        ...

    def subscribe(
        self, event_type: type[DomainEvent], handler: EventHandler
    ) -> None:
        """Register a handler for events of `event_type` (or any subclass)."""
        ...
