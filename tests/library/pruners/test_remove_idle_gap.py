"""Tests for remove_idle_gap pruner."""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.step import Step
from workflow_mutation.library.pruners.remove_idle_gap import RemoveIdleGap


def _wf(steps: tuple[Step, ...]) -> Workflow:
    return Workflow(
        id="wf-1", name="t", goal="t", source_user="u", steps=steps
    )


class TestRemoveIdleGap:
    def test_detects_run_of_idle_steps(self) -> None:
        steps = (
            Step(id="a", action_type="click"),
            Step(id="b", action_type="click", preceded_by_idle=True),
            Step(id="c", action_type="click", preceded_by_idle=True),
            Step(id="d", action_type="click"),
        )
        m = RemoveIdleGap()
        matches = m.detect(_wf(steps))
        assert len(matches) == 1
        assert set(matches[0].site["step_ids"]) == {"b", "c"}

    def test_no_match_when_no_idle_steps(self) -> None:
        steps = (
            Step(id="a", action_type="click"),
            Step(id="b", action_type="click"),
        )
        assert RemoveIdleGap().detect(_wf(steps)) == []

    def test_apply_removes_matched_steps(self) -> None:
        steps = (
            Step(id="a", action_type="click"),
            Step(id="b", action_type="click", preceded_by_idle=True),
            Step(id="c", action_type="click"),
        )
        wf = _wf(steps)
        m = RemoveIdleGap()
        match = m.detect(wf)[0]
        result = m.apply(wf, match)
        kept = {s.id for s in result.after.steps}
        assert kept == {"a", "c"}
        assert result.reversible is True
        assert result.numeric_evidence["removed_count"] == 1

    def test_verify_passes_when_only_idle_removed(self) -> None:
        before = _wf(
            (
                Step(id="a", action_type="click"),
                Step(id="b", action_type="click", preceded_by_idle=True),
            )
        )
        after = _wf((Step(id="a", action_type="click"),))
        v = RemoveIdleGap().verify(before, after)
        assert v.passed

    def test_verify_fails_if_non_idle_removed(self) -> None:
        before = _wf(
            (
                Step(id="a", action_type="click"),
                Step(id="b", action_type="click"),
            )
        )
        after = _wf((Step(id="a", action_type="click"),))
        v = RemoveIdleGap().verify(before, after)
        assert not v.passed

    def test_blocked_when_idle_step_is_prerequisite(self) -> None:
        steps = (
            Step(id="a", action_type="click", preceded_by_idle=True),
            Step(id="b", action_type="click", prerequisites=("a",)),
        )
        # 'a' is referenced by 'b' so cannot be removed
        assert RemoveIdleGap().detect(_wf(steps)) == []
