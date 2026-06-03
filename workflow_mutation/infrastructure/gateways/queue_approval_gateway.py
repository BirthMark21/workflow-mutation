"""QueueApprovalGateway — non-blocking gateway that parks medium+ mutations.

Used in batch contexts (CI, bulk-mutate, headless deploys) where there's no
human at a terminal. Mutations needing approval are recorded but not applied.
Downstream UI / cron job calls `Approve.execute(...)` later.
"""

from __future__ import annotations

import logging

from workflow_mutation.application.ports.gateways.approval_gateway import (
    ApprovalGateway,
)
from workflow_mutation.domain.value_objects.mutation_result import MutationResult

logger = logging.getLogger(__name__)


class QueueApprovalGateway:
    """Always refuses inline; the caller writes the request to the queue."""

    def decide(self, result: MutationResult) -> bool:
        logger.info(
            "QueueApprovalGateway: parking mutation %s for offline review", result.name
        )
        return False


_ASSERT_PROTOCOL: ApprovalGateway = QueueApprovalGateway()  # type: ignore[assignment]
del _ASSERT_PROTOCOL
