from __future__ import annotations

from workflow_mutation.domain.exceptions.base import DomainError


class BudgetExhausted(DomainError):
    """A configured cap (e.g., daily mutation budget) has been exceeded."""
