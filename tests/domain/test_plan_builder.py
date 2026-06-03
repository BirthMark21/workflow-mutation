"""Tests for the PlanBuilder domain service."""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.services.plan_builder import PlanBuilder
from workflow_mutation.domain.value_objects.policy import SAFE_ONLY, get_policy
from workflow_mutation.domain.value_objects.step import Step
from workflow_mutation.library.pruners.remove_idle_gap import RemoveIdleGap
from workflow_mutation.library.transformers.swap_ui_to_api import SwapUiToApi


def _wf():  # type: ignore[no-untyped-def]
    return Workflow(
        id="w",
        name="t",
        goal="t",
        source_user="u",
        steps=(
            Step(id="a", action_type="click"),
            Step(id="b", action_type="click", preceded_by_idle=True),
            Step(id="c", action_type="click", preceded_by_idle=True),
            Step(id="d", action_type="click"),
        ),
    )


def test_plan_under_safe_only_selects_only_safe():
    plan = PlanBuilder().build(
        workflow=_wf(), policy=SAFE_ONLY, mutations=[RemoveIdleGap, SwapUiToApi]
    )
    names = {i.mutation_name for i in plan.items}
    # Only the safe pruner should appear under safe_only
    assert "remove_idle_gap" in names
    assert "swap_ui_to_api" not in names


def test_plan_score_total_nonnegative():
    plan = PlanBuilder().build(
        workflow=_wf(), policy=get_policy("aggressive"), mutations=[RemoveIdleGap]
    )
    assert plan.score_total >= 0.0
