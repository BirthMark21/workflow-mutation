"""Messaging adapters — event bus implementations."""

from workflow_mutation.infrastructure.messaging.in_memory_event_bus import (
    InMemoryEventBus,
)

__all__ = ["InMemoryEventBus"]
