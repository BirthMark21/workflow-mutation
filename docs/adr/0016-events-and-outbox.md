# ADR-0016: Domain Events + Outbox pattern

- **Status**: Accepted
- **Date**: 2026-06-03

## Decision

Every state-changing use case emits a domain event. The `EventBus` port
dispatches to subscribed handlers. The SQLite-backed
`PersistentEventBus` implements the outbox pattern: events are written to
`event_outbox` BEFORE handlers run, with `delivered=0`. Successful
handlers flip `delivered=1`. A restart replays the undelivered tail.

## Why

- Decouples cross-cutting concerns (metrics, alarms, calibration triggers)
  from use cases.
- At-least-once delivery survives process crashes mid-handler.

## Consequences

- Event schema needs versioning (we use the class name + Pydantic fields).
