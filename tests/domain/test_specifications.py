"""Tests for composable specifications."""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.specifications.duration_sane import DurationSaneSpec
from workflow_mutation.domain.specifications.effect_preserved import EffectPreservedSpec
from workflow_mutation.domain.specifications.output_preserved import OutputPreservedSpec
from workflow_mutation.domain.value_objects.effect_spec import EffectSpec
from workflow_mutation.domain.value_objects.output_spec import OutputSpec
from workflow_mutation.domain.value_objects.step import Step


def _wf(**kw):  # type: ignore[no-untyped-def]
    return Workflow(id="w", name="t", goal="t", source_user="u", **kw)


def test_output_preserved_holds():
    step = Step(id="a", action_type="click")
    o = OutputSpec(name="r", type="str", from_step_id="a")
    before = _wf(steps=(step,), output_spec=(o,))
    after = before
    assert OutputPreservedSpec().is_satisfied_by(before, after)


def test_output_preserved_fails():
    step = Step(id="a", action_type="click")
    before = _wf(steps=(step,), output_spec=(OutputSpec(name="r", type="str", from_step_id="a"),))
    after = before.model_copy(update={"output_spec": ()})
    assert not OutputPreservedSpec().is_satisfied_by(before, after)


def test_effect_preserved():
    e = EffectSpec(kind="api_call", target="https://x.com/p")
    before = _wf(effect_set=(e,))
    after = before
    assert EffectPreservedSpec().is_satisfied_by(before, after)
    after2 = before.model_copy(update={"effect_set": ()})
    assert not EffectPreservedSpec().is_satisfied_by(before, after2)


def test_duration_sane_default_80pct():
    spec = DurationSaneSpec()
    before = _wf(steps=(Step(id="a", action_type="click", duration_observed_ms=1000),))
    # 50% drop is sane
    after_ok = _wf(steps=(Step(id="a", action_type="click", duration_observed_ms=500),))
    assert spec.is_satisfied_by(before, after_ok)
    # 90% drop exceeds default threshold of 80%
    after_bad = _wf(steps=(Step(id="a", action_type="click", duration_observed_ms=100),))
    assert not spec.is_satisfied_by(before, after_bad)


def test_compose_and():
    spec = OutputPreservedSpec() & DurationSaneSpec()
    wf = _wf(steps=(Step(id="a", action_type="click", duration_observed_ms=100),))
    assert spec.is_satisfied_by(wf, wf)


def test_compose_not():
    spec = ~OutputPreservedSpec()
    step = Step(id="a", action_type="click")
    before = _wf(steps=(step,), output_spec=(OutputSpec(name="r", type="str", from_step_id="a"),))
    after = before.model_copy(update={"output_spec": ()})
    assert spec.is_satisfied_by(before, after)
