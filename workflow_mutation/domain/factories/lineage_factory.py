"""LineageFactory — facade over LineageTreeBuilder."""

from __future__ import annotations

from workflow_mutation.domain.entities.lineage import Lineage
from workflow_mutation.domain.services.lineage_tree_builder import LineageTreeBuilder
from workflow_mutation.domain.value_objects.ids import WorkflowId


class LineageFactory:
    _builder = LineageTreeBuilder()

    @classmethod
    def from_provenance(
        cls, *, workflow_id: WorkflowId | str, rows: list[dict]
    ) -> Lineage:
        return cls._builder.build(workflow_id=workflow_id, provenance_entries=rows)
