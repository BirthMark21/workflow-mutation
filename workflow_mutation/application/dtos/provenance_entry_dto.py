from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class ProvenanceEntryDTO(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: int
    mutation_run_id: str
    workflow_id: str
    mutation_name: str
    mutation_version: str
    status: str
    rationale: str
    tier1_passed: bool
    tier2_passed: bool
    applied_at: str
    prev_hash: str
    current_hash: str
    diff_summary: str = ""
