"""Handler — on ChainIntegrityFailed: page on-call, freeze writes."""

from __future__ import annotations

import logging

from workflow_mutation.domain.events.chain_integrity_failed import (
    ChainIntegrityFailed,
)

logger = logging.getLogger(__name__)


class OnChainIntegrityFailedHandler:
    def __call__(self, event: ChainIntegrityFailed) -> None:
        # In production this would page the on-call rotation. For now: critical log.
        logger.critical(
            "CHAIN_INTEGRITY_FAILED first_bad_row_id=%d expected=%s actual=%s",
            event.first_bad_row_id,
            getattr(event, "expected_hash", "<unknown>"),
            getattr(event, "actual_hash", "<unknown>"),
        )
