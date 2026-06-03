# ADR-0010: Separate repo (not under matebackend/)

- **Status**: Accepted
- **Date**: 2026-06-03

## Context

We could ship this as a submodule of `matebackend/` or as a sibling repo.

## Decision

`workflow_mutation/` lives as a sibling of `matebackend/`. Install via
`pip install -e ../workflow_mutation`. Matebackend imports it as a normal
library; no monorepo coupling.

## Consequences

- (+) Independent CI, versioning, and release cadence.
- (+) Other consumers (a future Streamlit dashboard, a CLI tool) can
      depend on the SDK without pulling in matebackend.
- (–) Coordinating breaking changes needs explicit version pinning.
