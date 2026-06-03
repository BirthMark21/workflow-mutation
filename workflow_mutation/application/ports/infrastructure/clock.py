"""Clock port — time source abstraction (for testability)."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class Clock(Protocol):
    """Source of wall-clock timestamps.

    ISO-8601 string return keeps the port format-agnostic; adapters use
    whatever underlying type they prefer.
    """

    def now_iso(self) -> str:
        """Return current UTC time as ISO-8601 string."""
        ...
