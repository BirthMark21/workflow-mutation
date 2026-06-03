"""MutateWorkflow use case — end-to-end mutation of one workflow.

Top-level orchestrator. Loads workflow → plans → applies (with verifier) →
persists provenance → returns DTO.

All dependencies are ports (constructor-injected). Composition root builds
this with real adapters; tests build it with in-memory fakes.
"""

from __future__ import annotations

from workflow_mutation.application.commands.mutate_workflow_command import (
    MutateWorkflowCommand,
)
from workflow_mutation.application.dtos.apply_report_dto import (
    AppliedItemDto,
    ApplyReportDto,
)
from workflow_mutation.application.dtos.mutate_result_dto import MutateResultDto
from workflow_mutation.application.ports.gateways.approval_gateway import (
    ApprovalGateway,
)
from workflow_mutation.application.ports.infrastructure.clock import Clock
from workflow_mutation.application.ports.infrastructure.id_generator import IdGenerator
from workflow_mutation.application.ports.repositories.provenance_repository import (
    ProvenanceRepository,
)
from workflow_mutation.application.ports.repositories.workflow_repository import (
    WorkflowRepository,
)
from workflow_mutation.application.use_cases.plan_mutations import (
    Plan,
    PlanMutations,
)
from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.services.workflow_verifier import WorkflowVerifier
from workflow_mutation.domain.value_objects.policy import Policy, get_policy
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)


class MutateWorkflow:
    """End-to-end mutation use case.

    Dependencies (constructor-injected):
    - workflow_repo:   WorkflowRepository  (load source workflow)
    - provenance_repo: ProvenanceRepository (write hash-chained audit log)
    - clock:           Clock               (timestamps)
    - id_gen:          IdGenerator         (mutation_run_id)
    - verifier:        WorkflowVerifier    (tier 1 + tier 2 checks)
    - approval_gateway: ApprovalGateway | None  (human gate for medium+ risk)
    """

    def __init__(
        self,
        *,
        workflow_repo: WorkflowRepository,
        provenance_repo: ProvenanceRepository,
        clock: Clock,
        id_gen: IdGenerator,
        verifier: WorkflowVerifier,
        approval_gateway: ApprovalGateway | None = None,
    ) -> None:
        self._workflow_repo = workflow_repo
        self._provenance_repo = provenance_repo
        self._clock = clock
        self._id_gen = id_gen
        self._verifier = verifier
        self._approval_gateway = approval_gateway

    def execute(self, cmd: MutateWorkflowCommand) -> MutateResultDto:
        # 1. Load workflow
        workflow = self._workflow_repo.get(cmd.workflow_id)
        policy = get_policy(cmd.policy_name)

        # 2. Plan
        planner = PlanMutations(workflow_repo=self._workflow_repo)
        plan = planner.plan_for(workflow, policy)

        # 3. Apply (with verifier + optional approval)
        run_id = self._id_gen.new_run_id()
        applied_items, after_workflow = self._apply_plan(plan, policy, run_id, cmd.dry_run)

        # 4. Build DTO + persist provenance (skip persistence on dry_run)
        provenance_ids: list[int] = []
        if not cmd.dry_run:
            for item in applied_items:
                entry_id = self._provenance_repo.append(
                    {
                        "mutation_run_id": run_id,
                        "workflow_id": cmd.workflow_id,
                        "mutation_name": item.mutation_name,
                        "mutation_version": item.mutation_version,
                        "match_site": dict(item.match_site),
                        "status": item.status,
                        "diff": [],
                        "rationale": item.rationale,
                        "confidence_raw": item.confidence,
                        "confidence_calibrated": None,
                        "weight_at_apply": None,
                        "tier1_passed": item.tier1_passed,
                        "tier2_passed": item.tier2_passed,
                        "tier2_failure_reasons": list(item.tier2_failure_reasons),
                        "heuristic_score": item.heuristic_score,
                        "numeric_evidence": {},
                        "source_pdd_id": None,
                        "cluster_id": None,
                        "peer_consensus_score": None,
                        "approved_by": None,
                        "approved_at": None,
                        "supersedes": None,
                        "applied_at": self._clock.now_iso(),
                    }
                )
                provenance_ids.append(entry_id)

        return MutateResultDto(
            mutation_run_id=run_id,
            workflow_id=cmd.workflow_id,
            apply_report=ApplyReportDto(
                workflow_id=cmd.workflow_id,
                items=tuple(applied_items),
            ),
            provenance_ids=tuple(provenance_ids),
        )

    # --- internal: apply walking ---

    def _apply_plan(
        self,
        plan: Plan,
        policy: Policy,
        run_id: str,
        dry_run: bool,
    ) -> tuple[list[AppliedItemDto], Workflow]:
        """Execute the plan against the workflow.

        Returns (items, final_workflow). On verifier failure of any single
        mutation, that mutation is skipped (rollback to pre-application state);
        subsequent mutations continue.
        """
        working = plan.workflow
        items: list[AppliedItemDto] = []

        for planned in plan.items:
            cls = planned.mutation_cls
            match = planned.match
            instance = cls()
            risk = getattr(cls, "risk", "high")
            name = getattr(cls, "name", "")
            version = getattr(cls, "version", "0.0.0")

            # Approval gating
            if policy.needs_approval(risk):
                tentative = instance.apply(working, match)
                if dry_run or self._approval_gateway is None:
                    items.append(
                        _to_dto(
                            name=name,
                            version=version,
                            match_site=dict(match.site),
                            status="pending_approval",
                            diffs_count=len(tentative.diffs),
                            rationale=tentative.rationale,
                            confidence=tentative.confidence,
                            v=VerificationResult(
                                passed=False,
                                tier1_passed=False,
                                tier2_passed=False,
                            ),
                        )
                    )
                    continue
                if not self._approval_gateway.decide(tentative):
                    items.append(
                        _to_dto(
                            name=name,
                            version=version,
                            match_site=dict(match.site),
                            status="rejected",
                            diffs_count=len(tentative.diffs),
                            rationale=tentative.rationale,
                            confidence=tentative.confidence,
                            v=VerificationResult(
                                passed=False,
                                tier1_passed=False,
                                tier2_passed=False,
                            ),
                        )
                    )
                    continue
                result = tentative
            else:
                result = instance.apply(working, match)

            # Verify
            v = self._verifier.verify(working, result.after)
            if not v.passed:
                items.append(
                    _to_dto(
                        name=name,
                        version=version,
                        match_site=dict(match.site),
                        status="verified_failed",
                        diffs_count=len(result.diffs),
                        rationale=result.rationale,
                        confidence=result.confidence,
                        v=v,
                    )
                )
                continue  # roll back: skip updating `working`

            # Commit
            steps_before = len(working.steps)
            working = result.after
            items.append(
                _to_dto(
                    name=name,
                    version=version,
                    match_site=dict(match.site),
                    status="applied",
                    diffs_count=len(result.diffs),
                    rationale=result.rationale,
                    confidence=result.confidence,
                    v=v,
                    numeric_evidence=dict(result.numeric_evidence),
                    steps_before=steps_before,
                    steps_after=len(result.after.steps),
                )
            )

        return items, working


def _to_dto(
    *,
    name: str,
    version: str,
    match_site: dict,
    status: str,
    diffs_count: int,
    rationale: str,
    confidence: float,
    v: VerificationResult,
    numeric_evidence: dict | None = None,
    steps_before: int = 0,
    steps_after: int = 0,
) -> AppliedItemDto:
    return AppliedItemDto(
        mutation_name=name,
        mutation_version=version,
        match_site=match_site,
        status=status,
        diffs_count=diffs_count,
        rationale=rationale,
        confidence=confidence,
        tier1_passed=v.tier1_passed,
        tier2_passed=v.tier2_passed,
        tier2_failure_reasons=v.failure_reasons,
        heuristic_score=v.heuristic_score,
        numeric_evidence=numeric_evidence or {},
        steps_before=steps_before,
        steps_after=steps_after,
    )
