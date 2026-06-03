"""Shared kernel — base typed-ID class for cross-bounded-context reuse."""

from __future__ import annotations

from pydantic import RootModel


class BaseId(RootModel[str]):
    def __str__(self) -> str:
        return self.root
