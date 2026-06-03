"""Port — empirical calibration curves per mutation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class CalibrationCurve:
    mutation_name: str
    knots_raw: tuple[float, ...]
    knots_calibrated: tuple[float, ...]
    n_samples: int
    ece: float = 0.0
    brier: float = 0.0


@runtime_checkable
class CalibrationRepository(Protocol):
    def get(self, mutation_name: str) -> CalibrationCurve | None: ...

    def save(self, curve: CalibrationCurve) -> None: ...

    def list_all(self) -> list[CalibrationCurve]: ...
