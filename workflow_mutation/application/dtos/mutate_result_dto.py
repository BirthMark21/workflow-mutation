"""MutateResultDto — outcome of one MutateWorkflow use case execution."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from workflow_mutation.application.dtos.apply_report_dto import ApplyReportDto


class MutateResultDto(BaseModel):
    model_config = ConfigDict(frozen=True)

    mutation_run_id: str
    workflow_id: str
    apply_report: ApplyReportDto
    provenance_ids: tuple[int, ...]
