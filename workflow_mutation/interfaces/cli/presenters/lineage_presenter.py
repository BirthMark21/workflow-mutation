"""Format a LineageDTO for the CLI as an indented tree."""

from __future__ import annotations


def present(lineage_dto) -> str:  # type: ignore[no-untyped-def]
    if not lineage_dto.nodes:
        return f"lineage for {lineage_dto.workflow_id}: (empty)"
    lines = [
        f"lineage for {lineage_dto.workflow_id} (depth={lineage_dto.depth}):"
    ]
    for i, n in enumerate(lineage_dto.nodes):
        prefix = "└─ " if i == len(lineage_dto.nodes) - 1 else "├─ "
        lines.append(
            f"  {prefix}#{n.provenance_entry_id} "
            f"{n.mutation_name}@{n.mutation_version}  "
            f"{n.applied_at}  ({n.diff_summary[:60]})"
        )
    return "\n".join(lines)
