# ADR-0002: Hexagonal (Ports & Adapters) Architecture

- **Status**: Accepted
- **Date**: 2026-06-03

## Context

The SDK has multiple kinds of "edges": it reads from `matebackend/workflows.db`
(production SQLite), writes provenance to a separate SQLite, may write back to
matebackend later, exposes a CLI, and will eventually be embedded by other
Python services. Each of those edges is a separate concern with a separate
testability profile.

A flat design where the domain knows about SQLite, Click, or the file system
would be fast to start and painful to maintain. We need the domain to remain
ignorant of every infrastructural choice.

## Decision

Adopt Hexagonal Architecture / Ports & Adapters:

- **Domain** (`domain/`) holds entities, value objects, events, services,
  specifications. Pure Python + Pydantic. No I/O. No framework imports.
- **Application** (`application/`) holds use cases, commands, DTOs, and the
  **ports** (Protocols) that describe what the domain needs from the outside.
- **Infrastructure** (`infrastructure/`) holds the **adapters** that implement
  those ports — SQLite repositories, the system clock, the in-memory event bus.
- **Interfaces** (`interfaces/`) holds inbound adapters: the Click CLI today,
  HTTP / RPC tomorrow.
- **Composition root** (`composition_root.py`) is the single place where
  ports are wired to concrete adapters — `build_for_runtime()` for prod,
  `build_for_tests()` for tests.

The dependency rule is strict: outer layers depend inward, never the other
way around. `domain` imports nothing from `application` or below.

## Consequences

- (+) Swapping SQLite for Postgres is a new adapter, not a domain rewrite.
- (+) Tests use `InMemoryWorkflowRepository` + `InMemoryProvenanceRepository`
      and run in milliseconds with no temp files.
- (+) The CLI is one of many possible inbound shapes.
- (–) More files. The mental cost of "where does this go?" is real until
      the team internalises the dependency rule.

## How to apply

When adding code, ask: *what does it depend on?*
- Depends only on other domain types → put it in `domain/`.
- Depends on a port → put it in `application/`.
- Depends on a concrete library (sqlite3, click, structlog, requests) → it's
  an adapter; put it in `infrastructure/` or `interfaces/`.
