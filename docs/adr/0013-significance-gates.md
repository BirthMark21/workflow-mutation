# ADR-0013: Statistical significance gates on weight updates

- **Status**: Accepted
- **Date**: 2026-06-03

## Context

Outcome-driven policy changes (auto-blocklist, risk-tier promotion) must
not fire on noise.

## Decision

All policy-level outcome-driven changes require:

- Auto-blocklist: n ≥ 50 AND 95% credible interval upper-bound < 0.5
- Risk promotion: n ≥ 100 AND lower-bound > 0.7
- Evolutionary chain promotion: child fitness CI excludes parent fitness CI

Multiple-comparison correction (Bonferroni) is applied when comparing
many mutations in a single A/B run.

## Consequences

- (+) Defensible quantitative basis for every policy change.
- (–) Slower learning curve in early deployment; we accept this for
      stability.
