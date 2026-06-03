# ADR-0014: Typed IDs (WorkflowId, StepId, MutationRunId, ApprovalRequestId, RowHash)

- **Status**: Accepted
- **Date**: 2026-06-03

## Decision

Each ID kind is a distinct Pydantic `RootModel[str]`. mypy enforces that a
`WorkflowId` is not accepted where a `StepId` is expected.

## Why

A bug where a step id flows into a workflow lookup silently misses the
target; typed IDs eliminate that class of bug. Cost is trivial wrapping
overhead at API boundaries (mitigated by factory helpers).
