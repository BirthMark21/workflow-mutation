"""SqliteKnowledgeGraphRepository — heterogeneous KG over employees/workflows/tools/time."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from workflow_mutation.application.ports.repositories.knowledge_graph_repository import (
    KgEdge,
    KgNode,
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS kg_nodes (
    id          TEXT PRIMARY KEY,
    type        TEXT NOT NULL,
    props_json  TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS ix_kg_nodes_type ON kg_nodes(type);

CREATE TABLE IF NOT EXISTS kg_edges (
    from_id     TEXT NOT NULL,
    to_id       TEXT NOT NULL,
    kind        TEXT NOT NULL,
    weight      REAL NOT NULL DEFAULT 1.0,
    PRIMARY KEY (from_id, to_id, kind),
    FOREIGN KEY (from_id) REFERENCES kg_nodes(id),
    FOREIGN KEY (to_id) REFERENCES kg_nodes(id)
);
CREATE INDEX IF NOT EXISTS ix_kg_edges_to ON kg_edges(to_id);
CREATE INDEX IF NOT EXISTS ix_kg_edges_kind ON kg_edges(kind);
"""


class SqliteKnowledgeGraphRepository:
    def __init__(self, db_path: str | Path) -> None:
        self._db_path = str(db_path)
        with self._conn() as c:
            c.executescript(_SCHEMA)

    def _conn(self) -> sqlite3.Connection:
        c = sqlite3.connect(self._db_path, timeout=300.0, isolation_level=None)
        c.execute("PRAGMA journal_mode=WAL;")
        c.execute("PRAGMA busy_timeout=300000;")
        c.execute("PRAGMA foreign_keys=ON;")
        return c

    def upsert_node(self, node: KgNode) -> None:
        with self._conn() as c:
            c.execute(
                "INSERT INTO kg_nodes (id, type, props_json) VALUES (?,?,?) "
                "ON CONFLICT(id) DO UPDATE SET type=excluded.type, "
                "props_json=excluded.props_json",
                (node.id, node.type, json.dumps(node.properties)),
            )

    def upsert_edge(self, edge: KgEdge) -> None:
        with self._conn() as c:
            c.execute(
                "INSERT INTO kg_edges (from_id, to_id, kind, weight) "
                "VALUES (?,?,?,?) ON CONFLICT(from_id, to_id, kind) DO UPDATE SET "
                "weight=excluded.weight",
                (edge.from_id, edge.to_id, edge.kind, edge.weight),
            )

    def get_node(self, node_id: str) -> KgNode | None:
        with self._conn() as c:
            row = c.execute(
                "SELECT id, type, props_json FROM kg_nodes WHERE id=?", (node_id,)
            ).fetchone()
        if row is None:
            return None
        return KgNode(id=row[0], type=row[1], properties=json.loads(row[2]))  # type: ignore[arg-type]

    def neighbors(
        self, node_id: str, *, edge_kind: str | None = None
    ) -> list[KgNode]:
        sql = (
            "SELECT n.id, n.type, n.props_json FROM kg_nodes n "
            "JOIN kg_edges e ON e.to_id=n.id WHERE e.from_id=?"
        )
        params: tuple = (node_id,)
        if edge_kind:
            sql += " AND e.kind=?"
            params = (node_id, edge_kind)
        with self._conn() as c:
            rows = c.execute(sql, params).fetchall()
        return [
            KgNode(id=r[0], type=r[1], properties=json.loads(r[2]))  # type: ignore[arg-type]
            for r in rows
        ]

    def shortest_path(self, from_id: str, to_id: str) -> list[str]:
        """BFS shortest path. Returns empty list if unreachable."""
        if from_id == to_id:
            return [from_id]
        with self._conn() as c:
            edges = c.execute("SELECT from_id, to_id FROM kg_edges").fetchall()
        adj: dict[str, list[str]] = {}
        for f, t in edges:
            adj.setdefault(f, []).append(t)
        visited = {from_id}
        queue: list[tuple[str, list[str]]] = [(from_id, [from_id])]
        while queue:
            node, path = queue.pop(0)
            for nxt in adj.get(node, []):
                if nxt == to_id:
                    return path + [nxt]
                if nxt in visited:
                    continue
                visited.add(nxt)
                queue.append((nxt, path + [nxt]))
        return []
