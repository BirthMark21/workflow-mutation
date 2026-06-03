"""PersistentEventBus — SQLite outbox-pattern dispatcher.

Events are first written to an outbox table; handlers are invoked AFTER the
event row is committed. This guarantees at-least-once delivery: if a handler
crashes, the event remains in the outbox and is re-delivered on next run.
"""

from __future__ import annotations

import json
import logging
import sqlite3
from pathlib import Path

from workflow_mutation.application.ports.infrastructure.event_bus import (
    EventHandler,
)
from workflow_mutation.domain.events.base import DomainEvent

logger = logging.getLogger(__name__)


_SCHEMA = """
CREATE TABLE IF NOT EXISTS event_outbox (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id      TEXT NOT NULL,
    event_type    TEXT NOT NULL,
    aggregate_id  TEXT NOT NULL,
    occurred_at   TEXT NOT NULL,
    payload_json  TEXT NOT NULL,
    delivered     INTEGER NOT NULL DEFAULT 0,
    attempts      INTEGER NOT NULL DEFAULT 0,
    last_error    TEXT
);
CREATE INDEX IF NOT EXISTS ix_outbox_pending ON event_outbox(delivered);
"""


class PersistentEventBus:
    def __init__(self, db_path: str | Path) -> None:
        self._db_path = str(db_path)
        self._subscribers: dict[type[DomainEvent], list[EventHandler]] = {}
        with self._conn() as c:
            c.executescript(_SCHEMA)

    def _conn(self) -> sqlite3.Connection:
        c = sqlite3.connect(self._db_path, timeout=300.0, isolation_level=None)
        c.execute("PRAGMA journal_mode=WAL;")
        c.execute("PRAGMA busy_timeout=300000;")
        return c

    def subscribe(
        self, event_type: type[DomainEvent], handler: EventHandler
    ) -> None:
        self._subscribers.setdefault(event_type, []).append(handler)

    def publish(self, event: DomainEvent) -> None:
        payload = event.model_dump_json()
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO event_outbox (event_id, event_type, aggregate_id, "
                "occurred_at, payload_json) VALUES (?,?,?,?,?)",
                (
                    event.event_id,
                    type(event).__name__,
                    event.aggregate_id,
                    event.occurred_at,
                    payload,
                ),
            )
            row_id = cur.lastrowid
        # Synchronously dispatch to in-memory subscribers AFTER commit.
        for et, handlers in self._subscribers.items():
            if isinstance(event, et):
                for h in handlers:
                    try:
                        h(event)
                    except Exception as exc:
                        with self._conn() as c2:
                            c2.execute(
                                "UPDATE event_outbox SET attempts=attempts+1, "
                                "last_error=? WHERE id=?",
                                (str(exc), row_id),
                            )
                        logger.exception(
                            "PersistentEventBus handler failed: %s", exc
                        )
                        return
        with self._conn() as c:
            c.execute(
                "UPDATE event_outbox SET delivered=1 WHERE id=?", (row_id,)
            )

    def replay_undelivered(self, max_rows: int = 1000) -> int:
        """Replay every undelivered event to subscribers. Returns count handled."""
        with self._conn() as c:
            rows = c.execute(
                "SELECT id, event_type, payload_json FROM event_outbox "
                "WHERE delivered=0 ORDER BY id LIMIT ?",
                (max_rows,),
            ).fetchall()
        handled = 0
        for row_id, event_type, payload in rows:
            data = json.loads(payload)
            # Best-effort dispatch — reconstruction depends on registered subscribers.
            for et, handlers in self._subscribers.items():
                if et.__name__ != event_type:
                    continue
                try:
                    event = et.model_validate(data)
                except Exception:
                    continue
                for h in handlers:
                    try:
                        h(event)
                    except Exception as exc:
                        logger.exception("replay handler failed: %s", exc)
                        break
                else:
                    with self._conn() as c:
                        c.execute(
                            "UPDATE event_outbox SET delivered=1 WHERE id=?",
                            (row_id,),
                        )
                    handled += 1
        return handled
