# ADR-0007: Per-mutation semver

- **Status**: Accepted
- **Date**: 2026-06-03

## Context

The SDK ships dozens of mutations. A breaking change to one shouldn't bump
the whole SDK's major version, nor force users to roll every mutation
forward in lockstep.

## Decision

Each mutation class declares its own `version: str` (e.g., `"1.2.0"`).
Provenance records the version applied so audit + replay is reproducible
across SDK upgrades. Major-version bumps require a new mutation `name`
(or `name@v2`) — old name keeps working at the old behaviour.

## Consequences

- (+) Independent evolution per mutation.
- (+) Provenance trail is unambiguous: row → mutation@version pair.
- (–) Discipline: maintainers must remember to bump on breaking changes.
