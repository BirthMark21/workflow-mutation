"""PlanMutations use case — build an ordered execution plan from workflow + policy.

Pure orchestration. No I/O beyond reading the workflow via the
WorkflowRepository port. Detection logic lives in each Mutation.detect().
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from workflow_mutation.application.commands.plan_mutations_command import (
    PlanMutationsCommand,
)
from workflow_mutation.application.dtos.plan_dto import PlanDto, PlannedItemDto
from workflow_mutation.application.ports.repositories.workflow_repository import (
    WorkflowRepository,
)
from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.policy import Policy, get_policy
from workflow_mutation.domain.value_objects.risk_level import RISK_ORDER
from workflow_mutation.registry import all_mutations


@dataclass(frozen=True)
class PlannedItem:
    """Internal representation: (mutation_class, match, score)."""

    mutation_cls: type[Any]
    match: Match
    score: float


@dataclass
class Plan:
    """Internal representation: workflow + ordered planned items."""

    workflow: Workflow
    policy: Policy
    items: list[PlannedItem]


class PlanMutations:
    """Use case: workflow_id + policy → Plan.

    Dependencies (constructor-injected, hexagonal ports):
    - WorkflowRepository — to load the workflow
    """

    def __init__(self, *, workflow_repo: WorkflowRepository) -> None:
        self._workflow_repo = workflow_repo

    # --- domain-level plan-building (no Command) ---

    def plan_for(self, workflow: Workflow, policy: Policy) -> Plan:
        """Build a plan for an already-loaded workflow + policy."""
        candidates: list[tuple[type[Any], Match]] = []

        for mut_cls in all_mutations():
            if not policy.risk_allowed(getattr(mut_cls, "risk", "high")):
                continue
            if not policy.mutation_allowed(getattr(mut_cls, "name", "")):
                continue
            instance = mut_cls()
            for match in instance.detect(workflow):
                if match.confidence < policy.min_calibrated_confidence:
                    continue
                candidates.append((mut_cls, match))

        # Greedy: highest-score wins on overlapping site_ids + incompatible_with
        candidates.sort(key=lambda c: -_score(c[1]))
        selected: list[tuple[type[Any], Match]] = []
        for cls, match in candidates:
            incompat = set(getattr(cls, "incompatible_with", ()))
            if any(
                getattr(sel_cls, "name", "") in incompat for sel_cls, _ in selected
            ):
                continue
            if any(_overlaps(match, sel_match) for _, sel_match in selected):
                continue
            selected.append((cls, match))

        def order_key(item: tuple[type[Any], Match]) -> tuple[int, float]:
            cls, match = item
            return (
                RISK_ORDER.get(getattr(cls, "risk", "high"), 99),
                -_score(match),
            )

        selected.sort(key=order_key)

        return Plan(
            workflow=workflow,
            policy=policy,
            items=[
                PlannedItem(mutation_cls=cls, match=match, score=_score(match))
                for cls, match in selected
            ],
        )

    # --- Command-driven entry point (use case method) ---

    def execute(self, cmd: PlanMutationsCommand) -> PlanDto:
        workflow = self._workflow_repo.get(cmd.workflow_id)
        policy = get_policy(cmd.policy_name)
        plan = self.plan_for(workflow, policy)

        items_dto = tuple(
            PlannedItemDto(
                mutation_name=getattr(item.mutation_cls, "name", ""),
                mutation_version=getattr(item.mutation_cls, "version", "0.0.0"),
                risk=getattr(item.mutation_cls, "risk", "high"),
                score=item.score,
                match_site=dict(item.match.site),
                rationale=item.match.rationale,
                confidence=item.match.confidence,
                estimated_value=item.match.estimated_value,
            )
            for item in plan.items
        )
        return PlanDto(
            workflow_id=cmd.workflow_id,
            policy_name=cmd.policy_name,
            items=items_dto,
        )


# --- helpers ---


def _score(match: Match) -> float:
    return max(0.0, match.estimated_value) * max(0.0, min(1.0, match.confidence))


def _overlaps(a: Match, b: Match) -> bool:
    a_ids = set(a.site.get("step_ids", []))
    b_ids = set(b.site.get("step_ids", []))
    return bool(a_ids & b_ids)
