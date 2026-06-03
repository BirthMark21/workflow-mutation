"""Tests for the EssentialityEvaluator domain service."""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.services.essentiality_evaluator import (
    EssentialityEvaluator,
)
from workflow_mutation.domain.value_objects.output_spec import OutputSpec
from workflow_mutation.domain.value_objects.step import Step


def _wf(**kw):  # type: ignore[no-untyped-def]
    return Workflow(id="w", name="t", goal="t", source_user="u", **kw)


def test_step_with_no_dependents_is_removable():
    wf = _wf(steps=(Step(id="a", action_type="click", confidence=0.5),))
    report = EssentialityEvaluator().evaluate(wf)
    assert report[0].essentiality == 0.0
    assert report[0].breaks_prereqs == 0


def test_step_referenced_as_prereq_is_essential():
    wf = _wf(
        steps=(
            Step(id="a", action_type="click"),
            Step(id="b", action_type="click", prerequisites=("a",)),
        )
    )
    report = EssentialityEvaluator().evaluate(wf)
    by_id = {r.step_id: r for r in report}
    assert by_id["a"].essentiality == 1.0
    assert by_id["a"].breaks_prereqs == 1


def test_step_producing_output_is_essential():
    wf = _wf(
        steps=(Step(id="a", action_type="click"),),
        output_spec=(OutputSpec(name="r", type="str", from_step_id="a"),),
    )
    report = EssentialityEvaluator().evaluate(wf)
    assert report[0].essentiality == 1.0
    assert report[0].breaks_outputs == 1


def test_essential_ids_threshold():
    wf = _wf(
        steps=(
            Step(id="a", action_type="click", confidence=0.5),
            Step(id="b", action_type="click", prerequisites=("a",), confidence=0.3),
            Step(id="c", action_type="click", confidence=0.2),
        )
    )
    essential = EssentialityEvaluator().essential_ids(wf, threshold=0.6)
    # 'a' has a dependent ('b') → essentiality = 1.0
    assert "a" in essential
    # 'b' and 'c' have low confidence and no dependents → below threshold
    assert "b" not in essential
    assert "c" not in essential
