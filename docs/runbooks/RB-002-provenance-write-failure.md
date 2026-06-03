# RB-002 — Provenance write failure rate elevated

## Symptoms
- Alarm: provenance write failures > 0.1% / 5 min
- Logs: `sqlite3.OperationalError: database is locked`

## Diagnostics
1. `lsof mutations.db` (or Windows equivalent) — who's holding the lock?
2. Verify WAL mode: `sqlite3 mutations.db "PRAGMA journal_mode;"` → `wal`
3. Disk free: `df -h $(dirname mutations.db)`

## Remediation
- If a stale process holds the lock: kill it, investigate why.
- If disk is full: free space; the SDK does not auto-prune.
- If WAL is off (unexpected): re-enable `PRAGMA journal_mode=WAL;`.

## Escalation
Page on-call after 30 minutes of sustained failure.
