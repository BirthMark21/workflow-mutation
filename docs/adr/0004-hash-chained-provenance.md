# ADR-0004: Hash-Chained Append-Only Provenance

- **Status**: Accepted
- **Date**: 2026-06-03

## Context

Every mutation must be auditable. "We removed step X" must be reconstructible
6 months later — what was removed, why, by which rule, on which row of the
source workflow, with which policy. We must also be able to detect if any of
that history has been edited.

A naïve `INSERT` into a SQLite table is a start, but a privileged user with
write access could rewrite a row and we'd never know.

## Decision

`SqliteProvenanceRepository` stores each mutation event as a row whose
`current_hash = SHA256(payload || prev_hash)`. The table is append-only by
convention (no DELETE/UPDATE in our code path). `verify_chain()` walks the
table and recomputes the chain; any tampered row breaks the next row's hash
and is reported.

Storage knobs:
- `journal_mode = WAL`, `busy_timeout = 300000` ms to survive concurrent
  reads during long mutation runs.
- `synchronous = NORMAL` (WAL-safe, faster than FULL).
- Every commit is per-row, not batched — partial failure leaves a coherent
  prefix of the chain, never a torn write.

## Consequences

- (+) Tamper-evident. A single edited byte in any row's payload breaks the
      chain at the next row.
- (+) Rebuilding the workflow at any historical point is `SELECT … WHERE
      mutation_run_id <= X`.
- (–) The hash chain forces serial appends within a process. For our scale
      (thousands of mutations per workflow, not millions) this is fine.
- (–) Recovering from a detected tamper is a manual operation; the SDK
      surfaces the corruption but doesn't repair it.

## How to apply

Any new persistent provenance must hash over the *immutable* payload only —
not over `id` or `created_at` (which are repository concerns). Add new fields
*before* hashing, and document the field order alongside the payload schema.
