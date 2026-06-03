# ADR-0018: Specifications over inline if-chains

- **Status**: Accepted
- **Date**: 2026-06-03

## Decision

Reusable boolean rules live in `domain/specifications/` as composable
`Specification` objects with `is_satisfied_by(before, after) -> bool` and
operator overloads (`&`, `|`, `~`).

## Why

- Same rule, multiple callers (verifier + planner + DSL): write once.
- Composable: `OutputPreservedSpec() & ~ConfidenceProtectedSpec()`.
- Testable in isolation.

## Consequences

- More classes. Mitigated by the spec base being ~50 lines.
