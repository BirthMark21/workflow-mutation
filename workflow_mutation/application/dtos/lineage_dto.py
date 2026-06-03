from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class LineageNodeDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    mutation_run_id: str
    mutation_name: str
    mutation_version: str
    applied_at: str
    provenance_entry_id: int
    parent_mutation_run_id: str | None = None
    diff_summary: str = ""


class LineageDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    workflow_id: str
    depth: int
    nodes: tuple[LineageNodeDTO, ...]
