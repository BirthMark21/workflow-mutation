"""IngestOutcome use case — fold an outcome signal into Bayesian weights."""

from __future__ import annotations

from dataclasses import dataclass

from workflow_mutation.application.commands.ingest_outcome_command import (
    IngestOutcomeCommand,
)
from workflow_mutation.application.ports.repositories.weights_repository import (
    BetaPosterior,
    WeightsRepository,
)


@dataclass(frozen=True)
class IngestOutcomeResult:
    mutation_run_id: str
    updates: tuple[BetaPosterior, ...]


class IngestOutcome:
    """Update Beta posteriors for every mutation applied in the run.

    The mutations to update come from a provenance lookup. To keep this
    decoupled, we accept an optional `applied_mutation_names` shortcut for
    callers that already know them (e.g. tests / handlers).
    """

    def __init__(self, *, weights_repo: WeightsRepository) -> None:
        self._weights = weights_repo

    def execute(
        self,
        cmd: IngestOutcomeCommand,
        applied_mutation_names: list[str],
    ) -> IngestOutcomeResult:
        updates: list[BetaPosterior] = []
        for name in applied_mutation_names:
            posterior = self._weights.update(
                mutation_name=name, success=cmd.success
            )
            updates.append(posterior)
        return IngestOutcomeResult(
            mutation_run_id=cmd.mutation_run_id,
            updates=tuple(updates),
        )
