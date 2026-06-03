"""Port — Bayesian Beta posteriors per (mutation, context)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class BetaPosterior:
    mutation_name: str
    context_key: str
    alpha: float
    beta: float
    n_samples: int

    @property
    def mean(self) -> float:
        return self.alpha / (self.alpha + self.beta)


@runtime_checkable
class WeightsRepository(Protocol):
    def get(self, mutation_name: str, context_key: str = "") -> BetaPosterior: ...

    def update(
        self, mutation_name: str, *, context_key: str = "", success: bool
    ) -> BetaPosterior: ...

    def list_all(self) -> list[BetaPosterior]: ...
