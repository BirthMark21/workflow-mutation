"""Preservation primitives — semantic anchors used by tier-2 verifier.

These primitives compute what outputs and effects a workflow produces, and
whether mutation preserved them. Used by domain.services.WorkflowVerifier and
mutation-specific verify() implementations.
"""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow


def compute_output_set(w: Workflow) -> set[str]:
    """Output names declared by the workflow's output_spec."""
    return {o.name for o in w.output_spec}


def compute_effect_set(w: Workflow) -> set[tuple[str, str]]:
    """Set of (kind, target) tuples in the workflow's effect_set."""
    return {(e.kind, e.target) for e in w.effect_set}


def outputs_preserved(before: Workflow, after: Workflow) -> tuple[bool, set[str]]:
    """Return (ok, lost_output_names)."""
    before_set = compute_output_set(before)
    after_set = compute_output_set(after)
    lost = before_set - after_set
    return (len(lost) == 0, lost)


def effects_preserved(
    before: Workflow, after: Workflow
) -> tuple[bool, set[tuple[str, str]]]:
    """Return (ok, lost_effect_tuples)."""
    before_set = compute_effect_set(before)
    after_set = compute_effect_set(after)
    lost = before_set - after_set
    return (len(lost) == 0, lost)


def causal_chain_intact(before: Workflow, after: Workflow) -> tuple[bool, list[str]]:
    """Verify each surviving step's prerequisites still resolve to surviving steps.

    Returns (ok, list_of_violation_descriptions).
    """
    surviving = {s.id for s in after.steps}
    violations: list[str] = []
    for s in after.steps:
        for p in s.prerequisites:
            if p not in surviving:
                violations.append(
                    f"step {s.id} references removed prerequisite {p}"
                )
    return (len(violations) == 0, violations)
