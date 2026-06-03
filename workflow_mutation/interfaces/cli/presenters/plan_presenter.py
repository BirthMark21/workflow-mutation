"""Format a PlanDTO for the CLI."""

from __future__ import annotations

import json


def present(plan_dto) -> str:  # type: ignore[no-untyped-def]
    return json.dumps(plan_dto.model_dump(), indent=2, sort_keys=True)
