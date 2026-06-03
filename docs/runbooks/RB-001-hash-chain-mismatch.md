# RB-001 — Provenance hash chain mismatch

## Symptoms
- Alarm: `provenance_chain_integrity_failures_total > 0`
- `python -m workflow_mutation verify-chain` returns a non-empty bad-row list

## Diagnostics
```bash
python -m workflow_mutation verify-chain
sqlite3 mutations.db "SELECT id, prev_hash, row_hash, mutation_run_id FROM workflow_mutations ORDER BY id LIMIT 50;"
```
The smallest bad id is the first tampered row.

## Remediation
1. **Freeze writes**: stop any active mutation runs.
2. **Snapshot** `mutations.db` to `mutations.db.bak.YYYYMMDD`.
3. **Investigate** the bad row's payload vs `prev_hash`. Common causes: a
   manual SQL edit, a partial restore, a backup overwrite.
4. If the row is genuinely corrupted and not recoverable from a backup,
   produce a `chain_recovery_run` provenance row that explicitly notes
   the break (do NOT silently rewrite hashes).
5. Resume writes only after `verify-chain` is clean from the recovery row
   forward.

## Escalation
Page the on-call rotation. Hash-chain breaks are SOC2-relevant. Open an
incident ticket; write a post-mortem.
