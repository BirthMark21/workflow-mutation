# RB-003 — Approval queue age

## Symptoms
- Oldest pending approval > 24 hours.
- Alarm: `approval_queue_age_seconds > 86400`.

## Diagnostics
```bash
python -m workflow_mutation list-pending
```

## Remediation
1. Triage: are the mutations safe to expire?
2. If yes: `python -m workflow_mutation rollback <id> --reason "approval expired"`.
3. If no: page the analyst lead.

## Escalation
After 72h, mutations auto-expire (policy `auto_expire_days: 7`).
