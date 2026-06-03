# ADR-0003: DDD Tactical Building Blocks

- **Status**: Accepted
- **Date**: 2026-06-03

## Context

Hexagonal architecture tells us *where* the domain lives, but not *how* to
shape it. Without further guidance, "domain" devolves into one big
`models.py`. The user explicitly asked for "entities, value objects, events,
specifications, factories, services, protocols, exceptions" — DDD's tactical
patterns.

## Decision

Inside `domain/` we organise by DDD building block:

| Folder | Holds | Examples |
|--------|-------|----------|
| `entities/` | Things with identity over time | `Workflow` (aggregate root) |
| `value_objects/` | Immutable values defined by their attributes | `Step`, `Edge`, `Policy`, `Match`, `MutationResult` |
| `events/` | Things that happened (past tense, immutable) | `MutationApplied`, `ApprovalRequested` |
| `services/` | Behaviour that doesn't fit a single entity | `WorkflowVerifier` |
| `specifications/` | Composable boolean predicates over the domain | `OutputPreservedSpec & DurationSaneSpec` |
| `protocols/` | Domain-level Protocols (e.g., the Mutation contract) | `Mutation` |
| `exceptions/` | Domain errors (not Python `RuntimeError`) | `WorkflowNotFound`, `PolicyViolation` |
| `factories/` | Construction logic too complex for `__init__` | (future) |

Application-layer ports (`application/ports/`) are separate Protocols
describing what the domain needs from the outside: repositories, gateways,
the clock, the id generator, the event bus.

## Consequences

- (+) New contributors can locate concepts: events are in `events/`, not
      buried in `workflow.py`.
- (+) `WorkflowVerifier` doesn't accumulate every verification rule — small,
      composable specs handle that.
- (+) Domain exceptions distinguish "could not find" from "policy refused".
- (–) Folder proliferation. The signal-to-noise ratio drops if we add
      one-class folders for things that don't need them. Resist.

## How to apply

When in doubt:
- Immutable + defined by attributes? → `value_objects/`.
- Has identity that persists across mutations? → `entities/`.
- Records a past fact? → `events/`.
- Yes/no question over the domain? → `specifications/`.
- "Did the system fail?" → `exceptions/`.
