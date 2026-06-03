"""Tests for counterfactual primitives."""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.output_spec import OutputSpec
from workflow_mutation.domain.value_objects.step import Step
from workflow_mutation.primitives.counterfactual import (
    compute_causality_score,
    simulate_removal,
)


def _wf(**kw):  # type: ignore[no-untyped-def]
    return Workflow(id="w", name="t", goal="t", source_user="u", **kw)


def test_removing_unreferenced_step_is_safe():
    wf = _wf(steps=(Step(id="a", action_type="click"),))
    result = simulate_removal(wf, "a")
    assert result.inputs_still_satisfied
    assert result.outputs_still_producible
    assert result.essentiality == 0.0


def test_removing_step_breaking_downstream_is_essential():
    wf = _wf(
        steps=(
            Step(id="a", action_type="click"),
            Step(id="b", action_type="click", prerequisites=("a",)),
        )
    )
    result = simulate_removal(wf, "a")
    assert not result.inputs_still_satisfied
    assert result.essentiality == 1.0


def test_removing_output_producer_is_essential():
    wf = _wf(
        steps=(Step(id="a", action_type="click"),),
        output_spec=(OutputSpec(name="r", type="str", from_step_id="a"),),
    )
    result = simulate_removal(wf, "a")
    assert not result.outputs_still_producible
    assert result.essentiality == 1.0


def test_causality_score_returns_per_step_map():
    wf = _wf(
        steps=(
            Step(id="a", action_type="click"),
            Step(id="b", action_type="click", prerequisites=("a",)),
        )
    )
    scores = compute_causality_score(wf)
    assert set(scores.keys()) == {"a", "b"}
    assert scores["a"] == 1.0
    assert scores["b"] == 0.0
