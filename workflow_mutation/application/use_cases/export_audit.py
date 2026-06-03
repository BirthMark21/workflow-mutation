"""ExportAudit use case — render the provenance trail as CSV / JSON."""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass

from workflow_mutation.application.ports.repositories.provenance_repository import (
    ProvenanceRepository,
)


@dataclass(frozen=True)
class AuditExport:
    workflow_id: str
    format: str  # "csv" | "json"
    payload: bytes


class ExportAudit:
    def __init__(self, *, provenance_repo: ProvenanceRepository) -> None:
        self._repo = provenance_repo

    def execute(self, *, workflow_id: str, format: str = "csv") -> AuditExport:
        rows = self._repo.list_for_workflow(workflow_id)
        if format == "json":
            payload = json.dumps(
                [
                    {
                        "id": r.id,
                        "mutation_run_id": r.mutation_run_id,
                        "workflow_id": r.workflow_id,
                        "mutation_name": r.mutation_name,
                        "mutation_version": r.mutation_version,
                        "status": r.status,
                        "rationale": r.rationale,
                        "tier1_passed": r.tier1_passed,
                        "tier2_passed": r.tier2_passed,
                        "applied_at": r.applied_at,
                        "prev_hash": r.prev_hash,
                        "current_hash": r.row_hash,
                    }
                    for r in rows
                ],
                indent=2,
            ).encode("utf-8")
        else:
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(
                [
                    "id",
                    "mutation_run_id",
                    "workflow_id",
                    "mutation_name",
                    "mutation_version",
                    "status",
                    "rationale",
                    "tier1_passed",
                    "tier2_passed",
                    "applied_at",
                    "prev_hash",
                    "current_hash",
                ]
            )
            for r in rows:
                writer.writerow(
                    [
                        r.id,
                        r.mutation_run_id,
                        r.workflow_id,
                        r.mutation_name,
                        r.mutation_version,
                        r.status,
                        r.rationale,
                        r.tier1_passed,
                        r.tier2_passed,
                        r.applied_at,
                        r.prev_hash,
                        r.row_hash,
                    ]
                )
            payload = buf.getvalue().encode("utf-8")
        return AuditExport(workflow_id=workflow_id, format=format, payload=payload)
