"""Tests for remove_dead_end_click pruner."""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.step import Step
from workflow_mutation.library.pruners.remove_dead_end_click import (
    RemoveDeadEndClick,
)


def _wf(steps: tuple[Step, ...]) -> Workflow:
    return Workflow(id="wf-1", name="t", goal="t", source_user="u", steps=steps)


class TestRemoveDeadEndClick:
    def test_detects_click_with_no_state_change(self) -> None:
        steps = (
            Step(id="a", action_type="click", caused_state_change=False),
            Step(id="b", action_type="click", caused_state_change=True),
        )
        matches = RemoveDeadEndClick().detect(_wf(steps))
        assert len(matches) == 1
        assert matches[0].site["step_ids"] == ["a"]

    def test_skips_non_click_actions(self) -> None:
        steps = (
            Step(id="a", action_type="type", caused_state_change=False),
        )
        assert RemoveDeadEndClick().detect(_wf(steps)) == []

    def test_skips_referenced_steps(self) -> None:
        steps = (
            Step(id="a", action_type="click", caused_state_change=False),
            Step(id="b", action_type="click", prerequisites=("a",)),
        )
        assert RemoveDeadEndClick().detect(_wf(steps)) == []

    def test_apply_drops_target(self) -> None:
        steps = (
            Step(id="a", action_type="click", caused_state_change=False),
            Step(id="b", action_type="click", caused_state_change=True),
        )
        wf = _wf(steps)
        m = RemoveDeadEndClick()
        match = m.detect(wf)[0]
        result = m.apply(wf, match)
        assert [s.id for s in result.after.steps] == ["b"]

    def test_verify_passes_when_legal(self) -> None:
        before = _wf(
            (
                Step(id="a", action_type="click", caused_state_change=False),
                Step(id="b", action_type="click", caused_state_change=True),
            )
        )
        after = _wf((Step(id="b", action_type="click", caused_state_change=True),))
        assert RemoveDeadEndClick().verify(before, after).passed

    def test_verify_fails_when_state_changing_removed(self) -> None:
        before = _wf(
            (
                Step(id="a", action_type="click", caused_state_change=True),
                Step(id="b", action_type="click", caused_state_change=True),
            )
        )
        after = _wf((Step(id="b", action_type="click", caused_state_change=True),))
        assert not RemoveDeadEndClick().verify(before, after).passed
