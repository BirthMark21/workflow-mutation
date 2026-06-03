"""LineageTreeBuilder — reconstructs a Lineage entity from provenance entries."""

from __future__ import annotations

from workflow_mutation.domain.entities.lineage import Lineage, LineageNode
from workflow_mutation.domain.value_objects.ids import WorkflowId


class LineageTreeBuilder:
    def build(
        self,
        *,
        workflow_id: WorkflowId | str,
        provenance_entries: list[dict],
    ) -> Lineage:
        """Reconstruct lineage from ordered provenance rows.

        Each provenance entry must have keys:
        mutation_run_id, mutation_name, mutation_version, applied_at, id.
        """
        wid = workflow_id if isinstance(workflow_id, WorkflowId) else WorkflowId(workflow_id)
        nodes: list[LineageNode] = []
        prev_mr: str | None = None
        for row in provenance_entries:
            mr = row.get("mutation_run_id", "")
            node = LineageNode(
                mutation_run_id=mr,
                mutation_name=row.get("mutation_name", ""),
                mutation_version=row.get("mutation_version", ""),
                applied_at=row.get("applied_at", ""),
                provenance_entry_id=int(row.get("id", 0)),
                parent_mutation_run_id=prev_mr,
                diff_summary=row.get("rationale", ""),
            )
            nodes.append(node)
            prev_mr = mr
        return Lineage(workflow_id=wid, nodes=tuple(nodes))
