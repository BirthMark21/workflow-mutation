"""Knowledge-graph primitives — composed atop the KnowledgeGraphRepository port."""

from __future__ import annotations

from workflow_mutation.application.ports.repositories.knowledge_graph_repository import (
    KgNode,
    KnowledgeGraphRepository,
)


def kg_query(
    repo: KnowledgeGraphRepository, *, node_id: str
) -> KgNode | None:
    return repo.get_node(node_id)


def kg_neighbors(
    repo: KnowledgeGraphRepository,
    *,
    node_id: str,
    edge_kind: str | None = None,
) -> list[KgNode]:
    return repo.neighbors(node_id, edge_kind=edge_kind)


def kg_shortest_path(
    repo: KnowledgeGraphRepository, *, from_id: str, to_id: str
) -> list[str]:
    return repo.shortest_path(from_id, to_id)


def kg_pagerank(
    repo: KnowledgeGraphRepository,
    node_ids: list[str],
    *,
    iterations: int = 20,
    damping: float = 0.85,
) -> dict[str, float]:
    """Naive PageRank over a slice of the KG.

    Not a substitute for a real graph engine, but sufficient for the SDK's
    "top-N tools by influence" reporting.
    """
    if not node_ids:
        return {}
    n = len(node_ids)
    rank = {nid: 1.0 / n for nid in node_ids}
    for _ in range(iterations):
        new_rank: dict[str, float] = {nid: (1.0 - damping) / n for nid in node_ids}
        for nid in node_ids:
            neighbors = [m.id for m in repo.neighbors(nid) if m.id in rank]
            if not neighbors:
                continue
            share = damping * rank[nid] / len(neighbors)
            for nb in neighbors:
                new_rank[nb] = new_rank.get(nb, 0.0) + share
        rank = new_rank
    return rank


def kg_induced_subgraph(
    repo: KnowledgeGraphRepository, *, seed: str, depth: int = 2
) -> list[KgNode]:
    visited: set[str] = {seed}
    frontier = [seed]
    out: list[KgNode] = []
    for _ in range(depth):
        new_frontier: list[str] = []
        for nid in frontier:
            for n in repo.neighbors(nid):
                if n.id not in visited:
                    visited.add(n.id)
                    new_frontier.append(n.id)
                    out.append(n)
        frontier = new_frontier
        if not frontier:
            break
    return out
