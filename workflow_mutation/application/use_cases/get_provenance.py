"""GetProvenance use case — fetch the provenance trail for one workflow."""

from __future__ import annotations

from workflow_mutation.application.dtos.provenance_entry_dto import (
    ProvenanceEntryDTO,
)
from workflow_mutation.application.ports.repositories.provenance_repository import (
    ProvenanceRepository,
)
from workflow_mutation.application.queries.get_provenance_query import (
    GetProvenanceQuery,
)


class GetProvenance:
    def __init__(self, *, provenance_repo: ProvenanceRepository) -> None:
        self._repo = provenance_repo

    def execute(self, query: GetProvenanceQuery) -> list[ProvenanceEntryDTO]:
        rows = self._repo.list_for_workflow(query.workflow_id)
        out: list[ProvenanceEntryDTO] = []
        for r in rows[: query.limit]:
            out.append(
                ProvenanceEntryDTO(
                    id=r.id,
                    mutation_run_id=r.mutation_run_id,
                    workflow_id=r.workflow_id,
                    mutation_name=r.mutation_name,
                    mutation_version=r.mutation_version,
                    status=r.status,
                    rationale=r.rationale,
                    tier1_passed=r.tier1_passed,
                    tier2_passed=r.tier2_passed,
                    applied_at=r.applied_at,
                    prev_hash=r.prev_hash,
                    current_hash=r.row_hash,
                    diff_summary=r.rationale,
                )
            )
        return out
