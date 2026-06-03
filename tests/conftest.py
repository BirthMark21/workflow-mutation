"""Shared pytest fixtures for workflow_mutation tests."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from workflow_mutation.composition_root import WorkflowMutationApp, build_for_tests
from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.step import Step
from workflow_mutation.infrastructure.persistence.memory.provenance_repository import (
    InMemoryProvenanceRepository,
)
from workflow_mutation.infrastructure.persistence.memory.workflow_repository import (
    InMemoryWorkflowRepository,
)


@pytest.fixture
def workflow_repo() -> InMemoryWorkflowRepository:
    return InMemoryWorkflowRepository()


@pytest.fixture
def provenance_repo() -> InMemoryProvenanceRepository:
    return InMemoryProvenanceRepository()


@pytest.fixture
def app(
    workflow_repo: InMemoryWorkflowRepository,
    provenance_repo: InMemoryProvenanceRepository,
) -> WorkflowMutationApp:
    return build_for_tests(
        workflow_repo=workflow_repo, provenance_repo=provenance_repo
    )


@pytest.fixture
def synthetic_noisy_workflow() -> Workflow:
    """A workflow with: 1 real step, 2 idle-prefixed dead-end clicks, 1 normal step."""
    real_a = Step(
        id="st-real-1",
        action_type="click",
        target="https://x.com/save",
        app_family="browser",
        caused_state_change=True,
        duration_observed_ms=500,
    )
    idle_1 = Step(
        id="st-idle-1",
        action_type="click",
        target="https://x.com/idle1",
        app_family="browser",
        preceded_by_idle=True,
        caused_state_change=False,
        duration_observed_ms=200,
    )
    idle_2 = Step(
        id="st-idle-2",
        action_type="click",
        target="https://x.com/idle2",
        app_family="browser",
        preceded_by_idle=True,
        caused_state_change=False,
        duration_observed_ms=300,
    )
    real_b = Step(
        id="st-real-2",
        action_type="click",
        target="https://x.com/confirm",
        app_family="browser",
        caused_state_change=True,
        duration_observed_ms=400,
    )
    return Workflow(
        id="wf-test-noisy",
        name="Synthetic Noisy",
        goal="Test mutation removes noise",
        source_user="EMP-0001",
        steps=(real_a, idle_1, idle_2, real_b),
    )


@pytest.fixture
def populated_app(
    app: WorkflowMutationApp,
    synthetic_noisy_workflow: Workflow,
    workflow_repo: InMemoryWorkflowRepository,
) -> Iterator[WorkflowMutationApp]:
    workflow_repo.add(synthetic_noisy_workflow)
    yield app
