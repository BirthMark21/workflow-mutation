"""YamlTaxonomyRepository — reads YAML files under a configurable dir.

Files expected (per SDD Section 14):
- destructive_actions.yaml
- form_fill_patterns.yaml
- api_swap_registry.yaml
- trigger_action_taxonomy.yaml
- tool_capabilities.yaml
- role_workflow_priors.yaml
- industry_template_library.yaml
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


class YamlTaxonomyRepository:
    def __init__(self, taxonomy_dir: str | Path) -> None:
        self._dir = Path(taxonomy_dir)
        self._cache: dict[str, dict[str, Any]] = {}

    def _load(self, taxonomy_name: str) -> dict[str, Any]:
        path = self._dir / f"{taxonomy_name}.yaml"
        if not path.exists():
            return {}
        with path.open("r", encoding="utf-8") as fp:
            data = yaml.safe_load(fp) or {}
        if not isinstance(data, dict):
            return {}
        return data

    def get(self, taxonomy_name: str) -> dict[str, Any]:
        if taxonomy_name not in self._cache:
            self._cache[taxonomy_name] = self._load(taxonomy_name)
        return self._cache[taxonomy_name]

    def reload(self) -> None:
        self._cache.clear()
