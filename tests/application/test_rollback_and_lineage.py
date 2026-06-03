"""Tests for the Rollback + GetLineage use cases."""

from __future__ import annotations

import pytest

from workflow_mutation.application.commands.rollback_command import RollbackCommand
from workflow_mutation.application.queries.get_lineage_query import GetLineageQuery
from workflow_mutation.application.use_cases.get_lineage import GetLineage
from workflow_mutation.application.use_cases.rollback import Rollback
from workflow_mutation.composition_root import WorkflowMutationApp
from workflow_mutation.domain.exceptions.rollback_impossible import RollbackImpossible


def _populate(populated_app: WorkflowMutationApp) -> int:
    from workflow_mutation.application.commands.mutate_workflow_command import (
        MutateWorkflowCommand,
    )

    result = populated_app.mutate_workflow.execute(
        MutateWorkflowCommand(workflow_id="wf-test-noisy", policy_name="safe_only")
    )
    return result.provenance_ids[0]


def test_rollback_appends_new_row(populated_app: WorkflowMutationApp) -> None:
    target = _populate(populated_app)
    use_case = Rollback(
        provenance_repo=populated_app.provenance_repo,
        clock=populated_app.clock,
        id_gen=populated_app.id_gen,
    )
    result = use_case.execute(RollbackCommand(provenance_entry_id=target))
    assert result.target_provenance_id == target
    assert result.new_provenance_id > target


def test_rollback_unknown_id_raises(populated_app: WorkflowMutationApp) -> None:
    use_case = Rollback(
        provenance_repo=populated_app.provenance_repo,
        clock=populated_app.clock,
        id_gen=populated_app.id_gen,
    )
    with pytest.raises(RollbackImpossible):
        use_case.execute(RollbackCommand(provenance_entry_id=99999))


def test_get_lineage_returns_dto(populated_app: WorkflowMutationApp) -> None:
    _populate(populated_app)
    use_case = GetLineage(provenance_repo=populated_app.provenance_repo)
    lineage = use_case.execute(GetLineageQuery(workflow_id="wf-test-noisy"))
    assert lineage.workflow_id == "wf-test-noisy"
    assert lineage.depth >= 1
