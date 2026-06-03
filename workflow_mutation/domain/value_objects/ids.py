"""Typed IDs — distinct value-object types for each kind of identifier.

Why typed IDs (ADR-016):
- Prevents passing a WorkflowId where a StepId is expected (mypy enforces)
- Self-documenting APIs
- Validation centralized
"""

from __future__ import annotations

from pydantic import RootModel


class WorkflowId(RootModel[str]):
    """Identifier for a Workflow aggregate. Mirrors `workflows.id` in matebackend."""

    def __str__(self) -> str:
        return self.root


class StepId(RootModel[str]):
    """Identifier for a Step value object within a workflow.

    Conventionally `st-<8hex>` from generation, or upstream-provided string.
    """

    def __str__(self) -> str:
        return self.root


class MutationRunId(RootModel[str]):
    """Identifier for one mutation pass (covers detect → apply → persist for one workflow).

    Conventionally `mr-<uuid4hex>`.
    """

    def __str__(self) -> str:
        return self.root


class ApprovalRequestId(RootModel[str]):
    """Identifier for an approval request (one row in the approval queue).

    Conventionally `ar-<uuid4hex>`.
    """

    def __str__(self) -> str:
        return self.root


class RowHash(RootModel[str]):
    """SHA-256 hex digest used in the provenance hash chain."""

    def __str__(self) -> str:
        return self.root
