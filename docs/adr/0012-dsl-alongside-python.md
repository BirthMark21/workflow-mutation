# ADR-0012: DSL for mutation authoring (alongside Python)

- **Status**: Accepted
- **Date**: 2026-06-03

## Context

Analysts and ops folks want to ship simple pruners without learning Python
fluently. Engineers want full Python for complex detection logic.

## Decision

Provide BOTH:
- **Python classes** for the full Mutation Protocol (existing path).
- **YAML DSL** compiled to a Mutation class via `dsl.compile_yaml(path)`.

DSL Phase 1 supports only `find_runs` + `remove_steps`. Authors who need
more reach for Python.

## Consequences

- (+) Lower onboarding bar for analysts.
- (+) Reviewable: a YAML diff is easier to read than a Python diff.
- (–) Two surfaces to maintain; DSL must stay a strict subset.
