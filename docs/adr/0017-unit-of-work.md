# ADR-0017: Unit of Work for multi-repo transactions

- **Status**: Accepted
- **Date**: 2026-06-03

## Decision

`UnitOfWork` is a context manager that wraps multi-repository writes in
one transaction. `SqliteUnitOfWork` shares a single sqlite3 connection
across registered repositories. Phase 1 ships with `TrivialUnitOfWork`
(no-op) and `SqliteUnitOfWork`.

## Why

Provenance + weights + KG updates for one mutation pass must commit
atomically; otherwise a crash leaves the system in an inconsistent state.

## Consequences

- Repositories built inside a UoW reuse its connection.
- Caller code reads naturally: `with uow: ... ; uow.commit()`.
