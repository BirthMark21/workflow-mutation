"""Port — exporter that writes mutated workflows back to matebackend schema."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from workflow_mutation.domain.entities.workflow import Workflow


@runtime_checkable
class ExporterGateway(Protocol):
    def export(self, workflow: Workflow, *, mutation_run_id: str) -> None: ...
