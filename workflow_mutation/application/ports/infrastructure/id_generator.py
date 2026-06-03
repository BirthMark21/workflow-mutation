"""IdGenerator port — UUID/ID source abstraction (for testability)."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class IdGenerator(Protocol):
    """Source of unique IDs (UUIDs, run IDs)."""

    def new_uuid(self) -> str:
        """Return a fresh UUID4 hex string (no dashes)."""
        ...

    def new_run_id(self) -> str:
        """Return a fresh mutation_run_id, e.g. 'mr-<uuid>'."""
        ...
