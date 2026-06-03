"""Tests for the Workflow aggregate's invariants and immutable update methods."""

from __future__ import annotations

import pytest

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.edge import Edge
from workflow_mutation.domain.value_objects.step import Step
from workflow_mutation.domain.value_objects.trigger import Trigger


def _step(sid: str, **kw) -> Step:  # type: ignore[no-untyped-def]
    return Step(id=sid, action_type=kw.pop("action_type", "click"), **kw)


def _wf(steps: tuple[Step, ...] = (), edges: tuple[Edge, ...] = ()) -> Workflow:
    return Workflow(
        id="wf-1", name="t", goal="t", source_user="u",
        steps=steps, edges=edges,
    )


class TestWorkflowAggregateInvariants:
    def test_empty_workflow_is_valid(self) -> None:
        wf = _wf()
        assert wf.steps == ()
        assert wf.topological_order() == []

    def test_duplicate_step_ids_rejected(self) -> None:
        with pytest.raises(ValueError, match="duplicate step IDs"):
            _wf(steps=(_step("a"), _step("a")))

    def test_missing_prerequisite_rejected(self) -> None:
        with pytest.raises(ValueError, match="references missing prerequisite"):
            _wf(steps=(_step("a", prerequisites=("ghost",)),))

    def test_edge_to_missing_step_rejected(self) -> None:
        with pytest.raises(ValueError, match="edge"):
            _wf(steps=(_step("a"),), edges=(Edge(from_id="a", to_id="ghost"),))

    def test_cycle_via_prerequisites_rejected(self) -> None:
        # a depends on b, b depends on a → cycle
        with pytest.raises(ValueError, match="cycle"):
            _wf(
                steps=(
                    _step("a", prerequisites=("b",)),
                    _step("b", prerequisites=("a",)),
                )
            )

    def test_immutability(self) -> None:
        wf = _wf(steps=(_step("a"),))
        with pytest.raises(Exception):  # pydantic validation error
            wf.steps = ()  # type: ignore[misc]

    def test_with_steps_returns_new_instance(self) -> None:
        wf = _wf(steps=(_step("a"),))
        new_wf = wf.with_steps(steps=(_step("a"), _step("b")))
        assert new_wf is not wf
        assert len(wf.steps) == 1
        assert len(new_wf.steps) == 2

    def test_topological_order(self) -> None:
        wf = _wf(
            steps=(
                _step("c", prerequisites=("b",)),
                _step("a"),
                _step("b", prerequisites=("a",)),
            )
        )
        order = [s.id for s in wf.topological_order()]
        # a must come before b which must come before c
        assert order.index("a") < order.index("b") < order.index("c")

    def test_with_trigger(self) -> None:
        wf = _wf()
        new_wf = wf.with_trigger(Trigger(kind="cron", expression="0 9 * * 1-5"))
        assert wf.trigger.kind == "manual"
        assert new_wf.trigger.kind == "cron"
