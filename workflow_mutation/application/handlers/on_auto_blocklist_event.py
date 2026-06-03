"""Handler — on AutoBlocklistEvent: notify analysts, update policy state."""

from __future__ import annotations

import logging

from workflow_mutation.domain.events.auto_blocklist_event import AutoBlocklistEvent

logger = logging.getLogger(__name__)


class OnAutoBlocklistEventHandler:
    def __call__(self, event: AutoBlocklistEvent) -> None:
        logger.warning(
            "AUTO_BLOCKLIST mutation=%s posterior_mean=%.3f n=%d threshold=%.3f",
            event.mutation_name,
            event.posterior_mean,
            event.n_samples,
            event.threshold,
        )
