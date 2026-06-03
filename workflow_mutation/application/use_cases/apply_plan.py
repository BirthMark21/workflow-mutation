"""ApplyPlan use case — execute an already-built plan against a workflow."""

from __future__ import annotations

from workflow_mutation.application.commands.apply_plan_command import (
    ApplyPlanCommand,
)
from workflow_mutation.application.commands.mutate_workflow_command import (
    MutateWorkflowCommand,
)
from workflow_mutation.application.dtos.mutate_result_dto import MutateResultDto
from workflow_mutation.application.use_cases.mutate_workflow import MutateWorkflow


class ApplyPlan:
    """Thin wrapper that forwards to MutateWorkflow.

    Phase 1: planning is re-done inside MutateWorkflow; this use case exists
    so callers that already hold a plan (e.g. after manual edits) can apply
    it. Phase 2 will accept the plan verbatim and bypass re-planning.
    """

    def __init__(self, *, mutate: MutateWorkflow) -> None:
        self._mutate = mutate

    def execute(self, cmd: ApplyPlanCommand) -> MutateResultDto:
        return self._mutate.execute(
            MutateWorkflowCommand(
                workflow_id=cmd.workflow_id,
                policy_name=cmd.policy_name,
                dry_run=cmd.dry_run,
                tenant_id=cmd.tenant_id,
            )
        )
