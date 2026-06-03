"""In-memory weights repository for tests."""

from __future__ import annotations

from workflow_mutation.application.ports.repositories.weights_repository import (
    BetaPosterior,
)


class InMemoryWeightsRepository:
    def __init__(self) -> None:
        self._store: dict[tuple[str, str], BetaPosterior] = {}

    def get(self, mutation_name: str, context_key: str = "") -> BetaPosterior:
        key = (mutation_name, context_key)
        return self._store.get(
            key,
            BetaPosterior(
                mutation_name=mutation_name,
                context_key=context_key,
                alpha=1.0,
                beta=1.0,
                n_samples=0,
            ),
        )

    def update(
        self, mutation_name: str, *, context_key: str = "", success: bool
    ) -> BetaPosterior:
        cur = self.get(mutation_name, context_key)
        new = BetaPosterior(
            mutation_name=mutation_name,
            context_key=context_key,
            alpha=cur.alpha + (1.0 if success else 0.0),
            beta=cur.beta + (0.0 if success else 1.0),
            n_samples=cur.n_samples + 1,
        )
        self._store[(mutation_name, context_key)] = new
        return new

    def list_all(self) -> list[BetaPosterior]:
        return list(self._store.values())
