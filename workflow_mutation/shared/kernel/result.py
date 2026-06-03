"""Shared kernel — Result[T, E] for explicit error handling.

Lightweight Rust-style Result. Use where raising would force callers into
try/except just to know if a call succeeded.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")
E = TypeVar("E")


@dataclass(frozen=True)
class Ok(Generic[T, E]):
    value: T

    @property
    def is_ok(self) -> bool:
        return True

    @property
    def is_err(self) -> bool:
        return False

    def unwrap(self) -> T:
        return self.value


@dataclass(frozen=True)
class Err(Generic[T, E]):
    error: E

    @property
    def is_ok(self) -> bool:
        return False

    @property
    def is_err(self) -> bool:
        return True

    def unwrap(self) -> T:
        raise ValueError(f"called unwrap on Err({self.error!r})")


Result = Ok[T, E] | Err[T, E]
