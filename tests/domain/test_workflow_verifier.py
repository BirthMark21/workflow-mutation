"""Tests for the WorkflowVerifier domain service."""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.services.workflow_verifier import WorkflowVerifier
from workflow_mutation.domain.value_objects.effect_spec import EffectSpec
from workflow_mutation.domain.value_objects.output_spec import OutputSpec
from workflow_mutation.domain.value_objects.step import Step


def _wf(steps: tuple[Step, ...] = (), **kw):  # type: ignore[no-untyped-def]
    return Workflow(
        id="wf-1", name="t", goal="t", source_user="u", steps=steps, **kw
    )


class TestTier1Structural:
    def test_passes_unchanged(self) -> None:
        v = WorkflowVerifier()
        wf = _wf(steps=(Step(id="a", action_type="click"),))
        ok, reasons = v.tier1(wf, wf)
        assert ok and reasons == []

    def test_goal_changed_fails(self) -> None:
        v = WorkflowVerifier()
        a = _wf()
        b = a.model_copy(update={"goal": "different"})
        ok, reasons = v.tier1(a, b)
        assert not ok
        assert any("goal" in r for r in reasons)

    def test_id_changed_fails(self) -> None:
        v = WorkflowVerifier()
        a = _wf()
        b = a.model_copy(update={"id": "wf-2"})
        ok, reasons = v.tier1(a, b)
        assert not ok
        assert any("id changed" in r for r in reasons)


class TestTier2Semantic:
    def test_passes_when_nothing_lost(self) -> None:
        v = WorkflowVerifier()
        wf = _wf(steps=(Step(id="a", action_type="click", duration_observed_ms=100),))
        ok, reasons, score = v.tier2(wf, wf)
        assert ok and reasons == []
        assert score == 1.0

    def test_duration_drop_over_threshold_fails(self) -> None:
        v = WorkflowVerifier(max_duration_drop_pct=50.0)
        before = _wf(steps=(
            Step(id="a", action_type="click", duration_observed_ms=1000),
            Step(id="b", action_type="click", duration_observed_ms=1000),
        ))
        after = _wf(steps=(Step(id="c", action_type="click", duration_observed_ms=50),))
        # Need to keep id consistent for tier1; tier2 only looks at totals
        after = after.model_copy(update={"id": "wf-1"})
        ok, reasons, _ = v.tier2(before, after)
        assert not ok
        assert any("duration dropped" in r for r in reasons)

    def test_lost_output_fails(self) -> None:
        v = WorkflowVerifier()
        step = Step(id="a", action_type="click")
        before = _wf(
            steps=(step,),
            output_spec=(OutputSpec(name="result", type="str", from_step_id="a"),),
        )
        # 'after' drops the output_spec
        after = before.model_copy(update={"output_spec": ()})
        ok, reasons, _ = v.tier2(before, after)
        assert not ok
        assert any("output_spec lost" in r for r in reasons)

    def test_lost_effect_fails(self) -> None:
        v = WorkflowVerifier()
        before = _wf(
            effect_set=(EffectSpec(kind="api_call", target="https://api.example/p"),),
        )
        after = before.model_copy(update={"effect_set": ()})
        ok, reasons, _ = v.tier2(before, after)
        assert not ok
        assert any("effect_set lost" in r for r in reasons)


class TestCombinedVerify:
    def test_both_tiers_pass(self) -> None:
        v = WorkflowVerifier()
        wf = _wf(steps=(Step(id="a", action_type="click"),))
        result = v.verify(wf, wf)
        assert result.passed
        assert result.tier1_passed and result.tier2_passed
