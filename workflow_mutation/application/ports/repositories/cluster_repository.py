"""Port — cross-staff workflow clusters."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class WorkflowCluster:
    cluster_id: str
    role: str
    member_workflow_ids: tuple[str, ...]
    template_id: str | None = None
    centroid_signature: str = ""


@runtime_checkable
class ClusterRepository(Protocol):
    def get_cluster_for_workflow(self, workflow_id: str) -> WorkflowCluster | None: ...

    def list_clusters_for_role(self, role: str) -> list[WorkflowCluster]: ...

    def save(self, cluster: WorkflowCluster) -> None: ...
