"""MineTemplates use case — induce canonical templates across workflow clusters."""

from __future__ import annotations

from dataclasses import dataclass

from workflow_mutation.application.ports.repositories.cluster_repository import (
    ClusterRepository,
)
from workflow_mutation.application.ports.repositories.workflow_repository import (
    WorkflowRepository,
)
from workflow_mutation.application.queries.mine_templates_query import (
    MineTemplatesQuery,
)


@dataclass(frozen=True)
class TemplateCandidate:
    template_id: str
    role: str
    cluster_id: str
    n_members: int
    support: float  # fraction of cluster that fits template
    signature: str  # LCS-derived shape


class MineTemplates:
    def __init__(
        self,
        *,
        cluster_repo: ClusterRepository,
        workflow_repo: WorkflowRepository,
    ) -> None:
        self._clusters = cluster_repo
        self._workflows = workflow_repo

    def execute(self, query: MineTemplatesQuery) -> list[TemplateCandidate]:
        out: list[TemplateCandidate] = []
        roles = [query.role] if query.role else []
        for role in roles:
            for cluster in self._clusters.list_clusters_for_role(role):
                if len(cluster.member_workflow_ids) < query.min_support:
                    continue
                out.append(
                    TemplateCandidate(
                        template_id=f"tmpl-{cluster.cluster_id}",
                        role=role,
                        cluster_id=cluster.cluster_id,
                        n_members=len(cluster.member_workflow_ids),
                        support=1.0,
                        signature=cluster.centroid_signature,
                    )
                )
        return out
