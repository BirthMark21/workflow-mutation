"""Tests for application use cases using in-memory port adapters."""

from __future__ import annotations

import pytest

from workflow_mutation.application.commands.mutate_workflow_command import (
    MutateWorkflowCommand,
)
from workflow_mutation.application.commands.plan_mutations_command import (
    PlanMutationsCommand,
)
from workflow_mutation.composition_root import WorkflowMutationApp
from workflow_mutation.domain.exceptions.workflow_not_found import WorkflowNotFound


class TestPlanMutations:
    def test_plan_safe_only_detects_idle_runs(
        self, populated_app: WorkflowMutationApp
    ) -> None:
        plan = populated_app.plan_mutations.execute(
            PlanMutationsCommand(workflow_id="wf-test-noisy", policy_name="safe_only")
        )
        # At least the idle-gap mutation should match
        names = {item.mutation_name for item in plan.items}
        assert "remove_idle_gap" in names

    def test_plan_unknown_workflow_raises(
        self, populated_app: WorkflowMutationApp
    ) -> None:
        with pytest.raises(WorkflowNotFound):
            populated_app.plan_mutations.execute(
                PlanMutationsCommand(workflow_id="ghost", policy_name="safe_only")
            )


class TestMutateWorkflow:
    def test_safe_only_run_applies_and_persists(
        self, populated_app: WorkflowMutationApp
    ) -> None:
        result = populated_app.mutate_workflow.execute(
            MutateWorkflowCommand(workflow_id="wf-test-noisy", policy_name="safe_only")
        )
        # mutation_run_id was generated
        assert result.mutation_run_id.startswith("mr-")
        # At least one mutation was applied
        applied = [i for i in result.apply_report.items if i.status == "applied"]
        assert len(applied) >= 1
        # Provenance was written
        assert len(result.provenance_ids) >= 1

    def test_dry_run_does_not_persist(
        self, populated_app: WorkflowMutationApp
    ) -> None:
        result = populated_app.mutate_workflow.execute(
            MutateWorkflowCommand(
                workflow_id="wf-test-noisy",
                policy_name="safe_only",
                dry_run=True,
            )
        )
        assert len(result.provenance_ids) == 0

    def test_chain_integrity_after_applies(
        self, populated_app: WorkflowMutationApp
    ) -> None:
        populated_app.mutate_workflow.execute(
            MutateWorkflowCommand(workflow_id="wf-test-noisy", policy_name="safe_only")
        )
        ok, bad = populated_app.provenance_repo.verify_chain()
        assert ok
        assert bad == []
