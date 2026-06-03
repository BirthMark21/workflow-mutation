"""Format an ApplyReportDto / MutateResultDto for the CLI."""

from __future__ import annotations

import json


def present_result(result_dto) -> str:  # type: ignore[no-untyped-def]
    return json.dumps(result_dto.model_dump(), indent=2, sort_keys=True)


def present_summary(result_dto) -> str:  # type: ignore[no-untyped-def]
    lines = [f"mutation_run_id: {result_dto.mutation_run_id}"]
    for item in result_dto.apply_report.items:
        lines.append(
            f"  - {item.mutation_name:<28}  {item.status:<18}  ({item.rationale})"
        )
    lines.append(f"provenance rows: {len(result_dto.provenance_ids)}")
    return "\n".join(lines)
