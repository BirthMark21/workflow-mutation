"""AnalyzeCrossStaff use case — surface cross-employee patterns + anomalies."""

from __future__ import annotations

from dataclasses import dataclass

from workflow_mutation.application.ports.repositories.cluster_repository import (
    ClusterRepository,
    WorkflowCluster,
)
from workflow_mutation.application.queries.analyze_cross_staff_query import (
    AnalyzeCrossStaffQuery,
)


@dataclass(frozen=True)
class ClusterReport:
    role: str
    clusters: tuple[WorkflowCluster, ...]
    avg_cluster_size: float


class AnalyzeCrossStaff:
    def __init__(self, *, cluster_repo: ClusterRepository) -> None:
        self._repo = cluster_repo

    def execute(self, query: AnalyzeCrossStaffQuery) -> ClusterReport:
        clusters = self._repo.list_clusters_for_role(query.role)
        filtered = tuple(
            c for c in clusters if len(c.member_workflow_ids) >= query.min_cluster_size
        )
        if not filtered:
            return ClusterReport(role=query.role, clusters=(), avg_cluster_size=0.0)
        avg = sum(len(c.member_workflow_ids) for c in filtered) / len(filtered)
        return ClusterReport(role=query.role, clusters=filtered, avg_cluster_size=avg)
