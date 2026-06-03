from __future__ import annotations

from workflow_mutation.domain.exceptions.base import DomainError


class VerifierFailedError(DomainError):
    """Tier 1 or Tier 2 verification failed for a mutation."""

    def __init__(
        self,
        mutation_name: str,
        failure_reasons: list[str] | None = None,
    ) -> None:
        self.mutation_name = mutation_name
        self.failure_reasons = list(failure_reasons or [])
        msg = (
            f"verifier failed for mutation {mutation_name!r}: "
            f"{'; '.join(self.failure_reasons) if self.failure_reasons else '<no details>'}"
        )
        super().__init__(msg)
