"""Counterfactual primitives — "what if this step didn't exist?".

These primitives back the SDD's essentiality scoring + the `flag_anomaly` /
`remove_dead_end_click` heuristics. Pure functions over the IR.
"""

from __future__ import annotations

from dataclasses import dataclass

from workflow_mutation.domain.entities.workflow import Workflow


@dataclass(frozen=True)
class CounterfactualResult:
    step_id: str
    inputs_still_satisfied: bool
    outputs_still_producible: bool
    effects_still_fire: bool
    essentiality: float  # 0.0 = removable, 1.0 = load-bearing


def simulate_removal(workflow: Workflow, step_id: str) -> CounterfactualResult:
    """Compute the consequence of removing `step_id` without actually mutating."""
    remaining = tuple(s for s in workflow.steps if s.id != step_id)
    remaining_ids = {s.id for s in remaining}

    inputs_ok = all(
        all(p in remaining_ids for p in s.prerequisites) for s in remaining
    )
    outputs_ok = all(o.from_step_id in remaining_ids for o in workflow.output_spec)
    effects_ok = all(
        all(sid in remaining_ids for sid in e.from_step_ids)
        for e in workflow.effect_set
    )
    score = 0.0 if (inputs_ok and outputs_ok and effects_ok) else 1.0
    return CounterfactualResult(
        step_id=step_id,
        inputs_still_satisfied=inputs_ok,
        outputs_still_producible=outputs_ok,
        effects_still_fire=effects_ok,
        essentiality=score,
    )


def score_step_essentiality(workflow: Workflow, step_id: str) -> float:
    return simulate_removal(workflow, step_id).essentiality


def compute_causality_score(workflow: Workflow) -> dict[str, float]:
    """Per-step causality score (0..1). Uses counterfactual removal."""
    return {s.id: score_step_essentiality(workflow, s.id) for s in workflow.steps}
