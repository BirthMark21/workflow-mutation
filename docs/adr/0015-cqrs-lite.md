# ADR-0015: CQRS-lite — Commands and Queries

- **Status**: Accepted
- **Date**: 2026-06-03

## Decision

Write paths use Command objects (`MutateWorkflowCommand`,
`RollbackCommand`, …). Read paths use Query objects
(`GetProvenanceQuery`, …). Use cases map 1:1 to one Command/Query.

## Why

- Explicit input shapes — no positional surprises.
- Audit logging is one place: log the Command at use-case entry.
- Use-case signatures stay regular: `execute(cmd) -> ResultDto`.

## Consequences

- More files, but each is small and clearly named.
