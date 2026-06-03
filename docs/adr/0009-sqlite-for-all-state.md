# ADR-0009: SQLite for all SDK state

- **Status**: Accepted
- **Date**: 2026-06-03

## Context

The SDK stores provenance, weights, calibration curves, KG nodes/edges,
clusters, anomaly inbox, and approval decisions. Choices: dedicated graph
DB (Neo4j), Postgres, or SQLite. The SDK targets offline-capable
deployments and zero managed services.

## Decision

SQLite for everything. WAL mode + `busy_timeout=300000` ms keeps reads fast
under concurrent writers. The KG is a two-table model (kg_nodes, kg_edges)
with appropriate indexes; PageRank and BFS run in-process.

## Consequences

- (+) Zero ops: no servers, no auth setup, no network calls.
- (+) Backups are file copies.
- (–) Single-writer per file; scaling beyond a few thousand workflows
      per day will need partitioning.
