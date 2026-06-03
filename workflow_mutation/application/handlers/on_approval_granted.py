"""Handler — on ApprovalGranted: apply queued mutation + nudge weights."""

from __future__ import annotations

import logging

from workflow_mutation.domain.events.approval_granted import ApprovalGranted

logger = logging.getLogger(__name__)


class OnApprovalGrantedHandler:
    def __call__(self, event: ApprovalGranted) -> None:
        logger.info(
            "ApprovalGranted ar=%s by=%s", event.approval_request_id, event.approved_by
        )
