"""Workflow → DOT / Mermaid / text renderers. No external binaries required."""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow


def to_dot(w: Workflow, *, diff_against: Workflow | None = None) -> str:
    """Render the workflow as a graphviz DOT string.

    If `diff_against` is supplied, removed steps are dashed red and added
    steps solid green.
    """
    removed_ids: set[str] = set()
    added_ids: set[str] = set()
    if diff_against is not None:
        before_ids = {s.id for s in diff_against.steps}
        after_ids = {s.id for s in w.steps}
        removed_ids = before_ids - after_ids
        added_ids = after_ids - before_ids
    lines: list[str] = [f"digraph wf_{w.id.replace('-', '_')} {{"]
    lines.append('  rankdir=LR;')
    lines.append('  node [shape=box, fontname="Helvetica"];')
    extras = (
        [s for s in diff_against.steps if s.id in removed_ids]
        if diff_against is not None
        else []
    )
    for s in (*w.steps, *extras):
        color = "black"
        style = "solid"
        if s.id in removed_ids:
            color = "red"
            style = "dashed"
        elif s.id in added_ids:
            color = "darkgreen"
        label = f"{s.id}\\n{s.action_type}"
        lines.append(
            f'  "{s.id}" [label="{label}", color="{color}", style="{style}"];'
        )
    seen_edges: set[tuple[str, str]] = set()
    for s in w.steps:
        for p in s.prerequisites:
            if (p, s.id) in seen_edges:
                continue
            seen_edges.add((p, s.id))
            lines.append(f'  "{p}" -> "{s.id}";')
    if diff_against is not None:
        for s in diff_against.steps:
            if s.id not in removed_ids:
                continue
            for p in s.prerequisites:
                if (p, s.id) in seen_edges:
                    continue
                seen_edges.add((p, s.id))
                lines.append(f'  "{p}" -> "{s.id}" [color="red", style="dashed"];')
    lines.append("}")
    return "\n".join(lines)


def to_mermaid(w: Workflow) -> str:
    """Render as Mermaid flowchart syntax."""
    lines = ["flowchart LR"]
    for s in w.steps:
        lines.append(f'    {s.id}["{s.id}<br/>{s.action_type}"]')
    for s in w.steps:
        for p in s.prerequisites:
            lines.append(f"    {p} --> {s.id}")
    return "\n".join(lines)


def to_text(w: Workflow) -> str:
    """Pure-text outline of the workflow."""
    lines = [f"Workflow {w.id}: {w.goal}"]
    for s in w.steps:
        prereq = f" ← {','.join(s.prerequisites)}" if s.prerequisites else ""
        lines.append(f"  - {s.id}: {s.action_type} [{s.target_kind}]{prereq}")
    return "\n".join(lines)
