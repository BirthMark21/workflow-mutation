"""Lineage entity — full ancestry tree for one workflow across mutation passes.

Identity shared with Workflow (same WorkflowId). Lifetime: grows forever.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from workflow_mutation.domain.value_objects.ids import WorkflowId


class LineageNode(BaseModel):
    model_config = ConfigDict(frozen=True)

    mutation_run_id: str
    mutation_name: str
    mutation_version: str
    applied_at: str
    provenance_entry_id: int
    parent_mutation_run_id: str | None = None
    diff_summary: str = ""


class Lineage(BaseModel):
    """Append-only chain of mutation runs for one workflow."""

    model_config = ConfigDict(frozen=True)

    workflow_id: WorkflowId
    nodes: tuple[LineageNode, ...] = ()

    def append(self, node: LineageNode) -> Lineage:
        return self.model_copy(update={"nodes": (*self.nodes, node)})

    def depth(self) -> int:
        return len(self.nodes)

    def last(self) -> LineageNode | None:
        return self.nodes[-1] if self.nodes else None
