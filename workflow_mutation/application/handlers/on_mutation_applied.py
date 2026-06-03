"""Handler — on MutationApplied: prep outcome attribution + emit metric."""

from __future__ import annotations

import logging

from workflow_mutation.domain.events.mutation_applied import MutationApplied

logger = logging.getLogger(__name__)


class OnMutationAppliedHandler:
    def __call__(self, event: MutationApplied) -> None:
        logger.info(
            "MutationApplied mutation=%s run=%s wf=%s diffs=%d conf=%.3f",
            event.mutation_name,
            event.mutation_run_id,
            event.aggregate_id,
            getattr(event, "diff_count", 0),
            getattr(event, "confidence_calibrated", 0.0),
        )
