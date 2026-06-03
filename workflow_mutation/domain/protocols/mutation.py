"""Mutation Protocol — the type contract every library mutation implements.

Hard rules (enforced by registry + CI):
- detect() MUST be pure (no DB writes, no network, no LLM)
- apply() MUST be deterministic (no LLM, no randomness, no clock branching)
- verify() does mutation-specific tier-2 checks (in addition to the generic
  WorkflowVerifier in domain.services)
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.risk_level import RiskLevel
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)


@runtime_checkable
class Mutation(Protocol):
    """Every library mutation implements this Protocol structurally.

    Implementations are dataclass-like classes with the listed class attributes
    and the three methods. The registry validates this at registration time.
    """

    name: str
    version: str
    risk: RiskLevel
    requires_approval: bool
    incompatible_with: tuple[str, ...]
    enables: tuple[str, ...]

    def detect(self, w: Workflow) -> list[Match]:
        """Return 0+ Match sites in this workflow.

        MUST be pure. May read taxonomy files via primitives.lookup_*. NO LLM,
        NO DB writes, NO network beyond explicit taxonomy lookups.
        """
        ...

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        """Transform at the match site.

        MUST be deterministic. NO LLM. NO randomness without explicit seeding.
        Returns a new Workflow + structured diff describing what changed.
        """
        ...

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        """Mutation-specific verification (in addition to the generic verifier).

        Generic tier-1 + tier-2 checks live in domain.services.WorkflowVerifier;
        this method is for invariants only this mutation knows about.
        """
        ...
