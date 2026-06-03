"""Port — taxonomy lookup (YAML files: destructive, form_fill, api_swap, ...)."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class TaxonomyRepository(Protocol):
    def get(self, taxonomy_name: str) -> dict[str, Any]: ...

    def reload(self) -> None: ...
