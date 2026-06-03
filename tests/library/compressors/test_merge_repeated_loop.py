"""Tests for merge_repeated_loop compressor."""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.step import Step
from workflow_mutation.library.compressors.merge_repeated_loop import (
    MergeRepeatedLoop,
)


def _wf(steps: tuple[Step, ...]) -> Workflow:
    return Workflow(id="wf-1", name="t", goal="t", source_user="u", steps=steps)


class TestMergeRepeatedLoop:
    def test_detects_3_identical_in_a_row(self) -> None:
        steps = tuple(
            Step(
                id=f"st-{i}",
                action_type="click",
                app_family="browser",
                duration_observed_ms=100,
            )
            for i in range(4)
        )
        matches = MergeRepeatedLoop().detect(_wf(steps))
        assert len(matches) == 1
        assert matches[0].site["count"] == 4

    def test_no_match_below_threshold(self) -> None:
        steps = (
            Step(id="a", action_type="click", app_family="browser"),
            Step(id="b", action_type="click", app_family="browser"),
        )
        assert MergeRepeatedLoop().detect(_wf(steps)) == []

    def test_no_match_when_app_family_differs(self) -> None:
        steps = (
            Step(id="a", action_type="click", app_family="browser"),
            Step(id="b", action_type="click", app_family="spreadsheet"),
            Step(id="c", action_type="click", app_family="browser"),
        )
        assert MergeRepeatedLoop().detect(_wf(steps)) == []

    def test_apply_collapses_into_batch_op(self) -> None:
        steps = tuple(
            Step(
                id=f"st-{i}",
                action_type="click",
                app_family="browser",
                duration_observed_ms=100,
            )
            for i in range(3)
        )
        wf = _wf(steps)
        m = MergeRepeatedLoop()
        match = m.detect(wf)[0]
        result = m.apply(wf, match)
        assert len(result.after.steps) == 1
        merged = result.after.steps[0]
        assert merged.action_type == "batch_op"
        assert merged.duration_observed_ms == 300
        assert merged.tags["merged_count"] == "3"

    def test_first_step_id_preserved(self) -> None:
        steps = tuple(
            Step(
                id=f"st-{i}",
                action_type="click",
                app_family="browser",
            )
            for i in range(3)
        )
        wf = _wf(steps)
        m = MergeRepeatedLoop()
        match = m.detect(wf)[0]
        result = m.apply(wf, match)
        assert result.after.steps[0].id == "st-0"
