"""Tests for the workflow visualization renderers."""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.step import Step
from workflow_mutation.visualization.renderer import to_dot, to_mermaid, to_text


def _wf():  # type: ignore[no-untyped-def]
    return Workflow(
        id="wf-1",
        name="t",
        goal="t",
        source_user="u",
        steps=(
            Step(id="a", action_type="click"),
            Step(id="b", action_type="click", prerequisites=("a",)),
        ),
    )


def test_dot_contains_nodes_and_edge():
    dot = to_dot(_wf())
    assert '"a"' in dot
    assert '"b"' in dot
    assert '"a" -> "b"' in dot


def test_mermaid_contains_arrows():
    m = to_mermaid(_wf())
    assert "a --> b" in m


def test_text_lists_steps():
    t = to_text(_wf())
    assert "a: click" in t
    assert "b: click" in t


def test_dot_diff_marks_removed_red():
    before = _wf()
    after = Workflow(
        id="wf-1",
        name="t",
        goal="t",
        source_user="u",
        steps=(Step(id="a", action_type="click"),),
    )
    dot = to_dot(after, diff_against=before)
    assert "red" in dot
