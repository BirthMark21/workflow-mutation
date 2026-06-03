# ADR-0008: `safe_only` is the default policy

- **Status**: Accepted
- **Date**: 2026-06-03

## Context

The SDK can apply mutations with risk = safe / low / medium / high. Some
mutations (e.g. `swap_ui_to_api`) modify external behavior. Operators
running it without thinking must NOT trigger destructive changes.

## Decision

The default policy is `safe_only`, which permits only `risk=safe` mutations
and never requests approval. Operators must explicitly select `standard`,
`aggressive`, or `audit_only` to enable broader work.

## Consequences

- (+) "Just run it" produces only safe pruning.
- (+) Mistakes are bounded; no surprise side-effects.
- (–) New users must learn the policy lever to access higher risk tiers.
