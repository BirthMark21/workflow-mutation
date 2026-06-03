"""Handler — on OutcomeIngested: trigger calibration recompute when sample bucket fills."""

from __future__ import annotations

import logging

from workflow_mutation.domain.events.outcome_ingested import OutcomeIngested

logger = logging.getLogger(__name__)


class OnOutcomeIngestedHandler:
    def __call__(self, event: OutcomeIngested) -> None:
        logger.info(
            "OutcomeIngested run=%s success_rate=%s step_delta=%d",
            event.mutation_run_id,
            event.success_rate,
            event.step_delta,
        )
