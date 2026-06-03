# ADR-0006: Shapley attribution for mutation chains

- **Status**: Accepted
- **Date**: 2026-06-03

## Context

When N mutations are applied to the same workflow and the downstream agent
build succeeds, which mutation gets the credit? Naively crediting the first
or last is wrong: pruners often enable transformers, so the chain matters.

## Decision

Use Shapley value attribution: each mutation's contribution is its marginal
effect averaged over all orderings of the chain. For N ≤ 8 we compute it
exactly; above 8 we sample 200 random orderings.

## Consequences

- (+) Fair, theoretically grounded credit assignment.
- (+) `borrow_peer_optimization` gains the right amount of weight when the
      borrowed step actually mattered.
- (–) For long chains, exact Shapley is O(2^N). Sampling acceptable trade.

## How to apply

Only score successful chains. Failed/rolled-back mutations skip Shapley and
fall straight to the failure tally.
