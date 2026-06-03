"""InMemoryEventBus — synchronous in-process event dispatcher.

Suitable for dev + tests + Phase 1 production. Handlers run synchronously in
the publisher's thread; exceptions in one handler do NOT stop other handlers
(they're logged and execution continues).
"""

from __future__ import annotations

import logging
from collections import defaultdict

from workflow_mutation.application.ports.infrastructure.event_bus import EventHandler
from workflow_mutation.domain.events.base import DomainEvent

logger = logging.getLogger(__name__)


class InMemoryEventBus:
    """Synchronous in-process event bus."""

    def __init__(self) -> None:
        self._subscribers: dict[type[DomainEvent], list[EventHandler]] = defaultdict(list)

    def publish(self, event: DomainEvent) -> None:
        """Dispatch synchronously to all matching handlers."""
        for event_type, handlers in list(self._subscribers.items()):
            if isinstance(event, event_type):
                for handler in handlers:
                    try:
                        handler(event)
                    except Exception as exc:  # noqa: BLE001 — handler isolation
                        logger.warning(
                            "event_bus: handler %r failed on %s: %s",
                            getattr(handler, "__name__", repr(handler)),
                            type(event).__name__,
                            exc,
                        )

    def subscribe(
        self, event_type: type[DomainEvent], handler: EventHandler
    ) -> None:
        self._subscribers[event_type].append(handler)
