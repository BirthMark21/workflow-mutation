# ADR-0005: Bayesian Beta posteriors for the outcome loop

- **Status**: Accepted
- **Date**: 2026-06-03

## Context

We need to score "is this mutation working in practice?" from a stream of
outcome signals (`success` / `failure`). Classical hypothesis testing wants
fixed sample sizes; ours grows online and is sometimes thin (a brand-new
mutation has 0 samples on day 1).

## Decision

Per (mutation, context) we maintain a Beta posterior with α (successes + 1)
and β (failures + 1). Posterior mean is α / (α + β). Auto-blocklist fires
only when:

1. n_samples ≥ `auto_blocklist_min_samples` (default 50)
2. The 95% credible interval lies entirely below `auto_blocklist_threshold`
   (default 0.4)

## Consequences

- (+) Calibration is online and shrinks toward truth as evidence grows.
- (+) Significance gate prevents flapping (one bad day doesn't blocklist).
- (–) Cold-start: first 50 samples need policy uncertainty handled by the
      planner (we fall back to raw confidence).

## How to apply

Don't read `posterior_mean` without also checking `n_samples`. Below the
sample floor, treat all mutations as equally uncertain.
