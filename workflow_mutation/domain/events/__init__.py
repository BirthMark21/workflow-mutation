"""Domain events — facts that happened, named in past tense.

Events are immutable value objects. They carry the minimum data needed by
consumers (handlers) — typically aggregate id, timestamp, and a small payload.

Use cases emit events; handlers (application.handlers) react. The EventBus
port wires them together.
"""

from workflow_mutation.domain.events.approval_granted import ApprovalGranted
from workflow_mutation.domain.events.approval_requested import ApprovalRequested
from workflow_mutation.domain.events.base import DomainEvent
from workflow_mutation.domain.events.chain_integrity_failed import ChainIntegrityFailed
from workflow_mutation.domain.events.mutation_applied import MutationApplied
from workflow_mutation.domain.events.mutation_rolled_back import MutationRolledBack
from workflow_mutation.domain.events.verifier_failed import VerifierFailed
from workflow_mutation.domain.events.workflow_loaded import WorkflowLoaded

__all__ = [
    "DomainEvent",
    "WorkflowLoaded",
    "MutationApplied",
    "MutationRolledBack",
    "VerifierFailed",
    "ApprovalRequested",
    "ApprovalGranted",
    "ChainIntegrityFailed",
]
