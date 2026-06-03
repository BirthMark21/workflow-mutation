"""Tests for SqliteKnowledgeGraphRepository."""

from __future__ import annotations

from pathlib import Path

from workflow_mutation.application.ports.repositories.knowledge_graph_repository import (
    KgEdge,
    KgNode,
)
from workflow_mutation.infrastructure.persistence.sqlite.knowledge_graph_repository import (
    SqliteKnowledgeGraphRepository,
)


def _seed(repo: SqliteKnowledgeGraphRepository) -> None:
    repo.upsert_node(KgNode(id="emp-1", type="employee", properties={"role": "finance"}))
    repo.upsert_node(KgNode(id="wf-1", type="workflow", properties={}))
    repo.upsert_node(KgNode(id="wf-2", type="workflow", properties={}))
    repo.upsert_edge(KgEdge(from_id="emp-1", to_id="wf-1", kind="owns"))
    repo.upsert_edge(KgEdge(from_id="wf-1", to_id="wf-2", kind="similar_to"))


def test_get_node_roundtrip(tmp_path: Path) -> None:
    repo = SqliteKnowledgeGraphRepository(tmp_path / "kg.db")
    _seed(repo)
    n = repo.get_node("emp-1")
    assert n is not None
    assert n.type == "employee"
    assert n.properties["role"] == "finance"


def test_neighbors_filter_by_kind(tmp_path: Path) -> None:
    repo = SqliteKnowledgeGraphRepository(tmp_path / "kg.db")
    _seed(repo)
    owned = repo.neighbors("emp-1", edge_kind="owns")
    assert [n.id for n in owned] == ["wf-1"]


def test_shortest_path(tmp_path: Path) -> None:
    repo = SqliteKnowledgeGraphRepository(tmp_path / "kg.db")
    _seed(repo)
    path = repo.shortest_path("emp-1", "wf-2")
    assert path == ["emp-1", "wf-1", "wf-2"]


def test_shortest_path_self(tmp_path: Path) -> None:
    repo = SqliteKnowledgeGraphRepository(tmp_path / "kg.db")
    _seed(repo)
    assert repo.shortest_path("emp-1", "emp-1") == ["emp-1"]
