"""Domain exceptions — one file per error type for clarity."""

from workflow_mutation.domain.exceptions.approval_timeout import ApprovalTimeout
from workflow_mutation.domain.exceptions.base import DomainError
from workflow_mutation.domain.exceptions.budget_exhausted import BudgetExhausted
from workflow_mutation.domain.exceptions.mutation_conflict import MutationConflict
from workflow_mutation.domain.exceptions.policy_violation import PolicyViolation
from workflow_mutation.domain.exceptions.rollback_impossible import RollbackImpossible
from workflow_mutation.domain.exceptions.verifier_failed_error import VerifierFailedError
from workflow_mutation.domain.exceptions.workflow_not_found import WorkflowNotFound

__all__ = [
    "DomainError",
    "WorkflowNotFound",
    "PolicyViolation",
    "MutationConflict",
    "VerifierFailedError",
    "ApprovalTimeout",
    "RollbackImpossible",
    "BudgetExhausted",
]
