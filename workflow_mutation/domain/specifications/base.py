"""Specification base — composable predicate over a (before, after) Workflow pair."""

from __future__ import annotations

from abc import ABC, abstractmethod

from workflow_mutation.domain.entities.workflow import Workflow


class Specification(ABC):
    """Predicate object over (before, after) workflow pairs.

    Subclasses implement `is_satisfied_by(before, after) -> bool`. Compose via
    & (AND), | (OR), ~ (NOT) operators.
    """

    @abstractmethod
    def is_satisfied_by(self, before: Workflow, after: Workflow) -> bool: ...

    def __and__(self, other: Specification) -> Specification:
        return _AndSpec(self, other)

    def __or__(self, other: Specification) -> Specification:
        return _OrSpec(self, other)

    def __invert__(self) -> Specification:
        return _NotSpec(self)


class _AndSpec(Specification):
    def __init__(self, a: Specification, b: Specification) -> None:
        self._a, self._b = a, b

    def is_satisfied_by(self, before: Workflow, after: Workflow) -> bool:
        return self._a.is_satisfied_by(before, after) and self._b.is_satisfied_by(before, after)


class _OrSpec(Specification):
    def __init__(self, a: Specification, b: Specification) -> None:
        self._a, self._b = a, b

    def is_satisfied_by(self, before: Workflow, after: Workflow) -> bool:
        return self._a.is_satisfied_by(before, after) or self._b.is_satisfied_by(before, after)


class _NotSpec(Specification):
    def __init__(self, a: Specification) -> None:
        self._a = a

    def is_satisfied_by(self, before: Workflow, after: Workflow) -> bool:
        return not self._a.is_satisfied_by(before, after)
