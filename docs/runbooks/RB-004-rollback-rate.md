# RB-004 — Mutation rollback rate elevated

## Symptoms
- Rollback rate > 10% over 24h.

## Diagnostics
```sql
SELECT mutation_name, COUNT(*) c
FROM workflow_mutations
WHERE status = 'rolled_back' AND applied_at > datetime('now', '-1 day')
GROUP BY mutation_name ORDER BY c DESC;
```

## Remediation
- Top offender: temporarily blocklist via policy `blocklist: [name]`.
- Diff its `mutation_version` against the previous; consider revert.
- Open a bug ticket with three real before/after diffs from provenance.
