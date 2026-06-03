"""MatebackendExporter — write mutated workflow back to matebackend's schema.

The SDK reads `matebackend/workflows.db` read-only via SqliteWorkflowRepository.
When mutation is complete, the agent builder (Gate 3) reads from the SAME
schema fields it always reads from (pdd_execution_step.*, workflow_inefficiency_classifications.*_json).

This exporter writes the mutated workflow into those existing fields — no new
schema introduced. Optionally stamps `analysis_run_id` on the workflows row
with the mutation_run_id for downstream traceability.

For Phase 1 this is a SKELETON. The actual export is a no-op; the contract is
in place. Phase 2 will fill in real writes once the matebackend integration
contract is fully specified.
"""

from __future__ import annotations

import logging
from pathlib import Path

from workflow_mutation.domain.entities.workflow import Workflow

logger = logging.getLogger(__name__)


class MatebackendExporter:
    """Phase-1 skeleton exporter.

    Future versions: open matebackend/workflows.db in WRITE mode (NOT read-only!),
    update `pdd_execution_step` rows, `workflow_inefficiency_classifications`
    *_json fields, and `workflows.analysis_run_id`.
    """

    def __init__(self, *, matebackend_db_path: str | Path) -> None:
        self._db_path = Path(matebackend_db_path)

    def export(self, workflow: Workflow, mutation_run_id: str) -> None:
        """Write the mutated workflow back into matebackend's schema.

        Phase 1: logs the intent and returns. No actual writes.
        Phase 2: implements the real export with a UnitOfWork.
        """
        logger.info(
            "MatebackendExporter.export: workflow_id=%s, mutation_run_id=%s, "
            "steps=%d, target=%s — Phase 1 SKELETON (no-op write)",
            workflow.id,
            mutation_run_id,
            len(workflow.steps),
            self._db_path,
        )
