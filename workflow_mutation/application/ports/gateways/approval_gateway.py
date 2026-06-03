"""ApprovalGateway — human approval for risk ≥ medium mutations.

Adapters may be synchronous (CLI prompt) or asynchronous (persisted queue +
notification). On TTL exceeded, adapters raise domain.exceptions.ApprovalTimeout.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from workflow_mutation.domain.value_objects.mutation_result import MutationResult


@runtime_checkable
class ApprovalGateway(Protocol):
    def decide(self, result: MutationResult) -> bool:
        """Return True to approve and apply, False to reject."""
        ...
