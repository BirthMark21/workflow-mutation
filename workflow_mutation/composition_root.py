"""Composition Root — the single place that wires ports to adapters.

All concrete dependencies (SQLite paths, real clock, real UUIDs) are
instantiated here and injected into application use cases. The rest of the
codebase only sees ports.

Two factories exposed:
- `build_for_runtime(...)` — production wiring with SQLite + system adapters
- `build_for_tests(...)`   — in-memory wiring for fast deterministic tests
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from workflow_mutation.application.ports.gateways.approval_gateway import (
    ApprovalGateway,
)
from workflow_mutation.application.ports.infrastructure.clock import Clock
from workflow_mutation.application.ports.infrastructure.event_bus import EventBus
from workflow_mutation.application.ports.infrastructure.id_generator import IdGenerator
from workflow_mutation.application.ports.repositories.provenance_repository import (
    ProvenanceRepository,
)
from workflow_mutation.application.ports.repositories.workflow_repository import (
    WorkflowRepository,
)
from workflow_mutation.application.use_cases.mutate_workflow import MutateWorkflow
from workflow_mutation.application.use_cases.plan_mutations import PlanMutations
from workflow_mutation.domain.services.workflow_verifier import WorkflowVerifier
from workflow_mutation.infrastructure.messaging.in_memory_event_bus import (
    InMemoryEventBus,
)
from workflow_mutation.infrastructure.persistence.memory.provenance_repository import (
    InMemoryProvenanceRepository,
)
from workflow_mutation.infrastructure.persistence.memory.workflow_repository import (
    InMemoryWorkflowRepository,
)
from workflow_mutation.infrastructure.persistence.sqlite.provenance_repository import (
    SqliteProvenanceRepository,
)
from workflow_mutation.infrastructure.persistence.sqlite.workflow_repository import (
    SqliteWorkflowRepository,
)
from workflow_mutation.infrastructure.system.clock import SystemClock
from workflow_mutation.infrastructure.system.id_generator import SystemIdGenerator


@dataclass
class WorkflowMutationApp:
    """The wired application facade.

    Holds constructed use cases + their dependencies. Inbound adapters (CLI,
    HTTP) hold a reference to this and call use cases through it.
    """

    plan_mutations: PlanMutations
    mutate_workflow: MutateWorkflow
    workflow_repo: WorkflowRepository
    provenance_repo: ProvenanceRepository
    clock: Clock
    id_gen: IdGenerator
    verifier: WorkflowVerifier
    approval_gateway: ApprovalGateway | None
    event_bus: EventBus


def build_for_runtime(
    *,
    matebackend_workflows_db_path: str | Path,
    mutations_db_path: str | Path,
    approval_gateway: ApprovalGateway | None = None,
) -> WorkflowMutationApp:
    """Build the app for production / dev runtime use.

    - workflow_repo reads from `matebackend_workflows_db_path` (read-only)
    - provenance_repo writes to `mutations_db_path` (hash-chained, append-only)
    - clock + id_gen are real system implementations
    - verifier uses defaults
    - approval_gateway optional (omit for safe-only batch runs)
    """
    workflow_repo: WorkflowRepository = SqliteWorkflowRepository(matebackend_workflows_db_path)
    provenance_repo: ProvenanceRepository = SqliteProvenanceRepository(mutations_db_path)
    clock: Clock = SystemClock()
    id_gen: IdGenerator = SystemIdGenerator()
    event_bus: EventBus = InMemoryEventBus()
    verifier = WorkflowVerifier()

    plan_uc = PlanMutations(workflow_repo=workflow_repo)
    mutate_uc = MutateWorkflow(
        workflow_repo=workflow_repo,
        provenance_repo=provenance_repo,
        clock=clock,
        id_gen=id_gen,
        verifier=verifier,
        approval_gateway=approval_gateway,
    )

    return WorkflowMutationApp(
        plan_mutations=plan_uc,
        mutate_workflow=mutate_uc,
        workflow_repo=workflow_repo,
        provenance_repo=provenance_repo,
        clock=clock,
        id_gen=id_gen,
        verifier=verifier,
        approval_gateway=approval_gateway,
        event_bus=event_bus,
    )


def build_for_tests(
    *,
    workflow_repo: WorkflowRepository | None = None,
    provenance_repo: ProvenanceRepository | None = None,
    clock: Clock | None = None,
    id_gen: IdGenerator | None = None,
    approval_gateway: ApprovalGateway | None = None,
) -> WorkflowMutationApp:
    """Build the app with in-memory adapters (or supplied fakes) for tests."""
    workflow_repo = workflow_repo or InMemoryWorkflowRepository()
    provenance_repo = provenance_repo or InMemoryProvenanceRepository()
    clock = clock or SystemClock()
    id_gen = id_gen or SystemIdGenerator()
    event_bus: EventBus = InMemoryEventBus()
    verifier = WorkflowVerifier()

    plan_uc = PlanMutations(workflow_repo=workflow_repo)
    mutate_uc = MutateWorkflow(
        workflow_repo=workflow_repo,
        provenance_repo=provenance_repo,
        clock=clock,
        id_gen=id_gen,
        verifier=verifier,
        approval_gateway=approval_gateway,
    )

    return WorkflowMutationApp(
        plan_mutations=plan_uc,
        mutate_workflow=mutate_uc,
        workflow_repo=workflow_repo,
        provenance_repo=provenance_repo,
        clock=clock,
        id_gen=id_gen,
        verifier=verifier,
        approval_gateway=approval_gateway,
        event_bus=event_bus,
    )
