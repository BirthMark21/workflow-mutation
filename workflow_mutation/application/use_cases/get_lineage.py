"""GetLineage use case — full ancestry tree for one workflow."""

from __future__ import annotations

from workflow_mutation.application.dtos.lineage_dto import LineageDTO, LineageNodeDTO
from workflow_mutation.application.ports.repositories.provenance_repository import (
    ProvenanceRepository,
)
from workflow_mutation.application.queries.get_lineage_query import GetLineageQuery
from workflow_mutation.domain.services.lineage_tree_builder import LineageTreeBuilder


class GetLineage:
    def __init__(
        self,
        *,
        provenance_repo: ProvenanceRepository,
        builder: LineageTreeBuilder | None = None,
    ) -> None:
        self._repo = provenance_repo
        self._builder = builder or LineageTreeBuilder()

    def execute(self, query: GetLineageQuery) -> LineageDTO:
        rows = self._repo.list_for_workflow(query.workflow_id)
        plain_rows: list[dict] = [
            {
                "id": r.id,
                "mutation_run_id": r.mutation_run_id,
                "mutation_name": r.mutation_name,
                "mutation_version": r.mutation_version,
                "applied_at": r.applied_at,
                "rationale": r.rationale,
            }
            for r in rows
        ]
        lineage = self._builder.build(
            workflow_id=query.workflow_id, provenance_entries=plain_rows
        )
        return LineageDTO(
            workflow_id=str(lineage.workflow_id),
            depth=lineage.depth(),
            nodes=tuple(
                LineageNodeDTO(
                    mutation_run_id=n.mutation_run_id,
                    mutation_name=n.mutation_name,
                    mutation_version=n.mutation_version,
                    applied_at=n.applied_at,
                    provenance_entry_id=n.provenance_entry_id,
                    parent_mutation_run_id=n.parent_mutation_run_id,
                    diff_summary=n.diff_summary,
                )
                for n in lineage.nodes
            ),
        )
