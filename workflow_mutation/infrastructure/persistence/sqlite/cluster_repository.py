"""SqliteClusterRepository — cross-staff workflow clusters."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from workflow_mutation.application.ports.repositories.cluster_repository import (
    WorkflowCluster,
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS cluster_templates (
    cluster_id           TEXT PRIMARY KEY,
    role                 TEXT NOT NULL,
    member_ids_json      TEXT NOT NULL DEFAULT '[]',
    template_id          TEXT,
    centroid_signature   TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS ix_cluster_role ON cluster_templates(role);
"""


class SqliteClusterRepository:
    def __init__(self, db_path: str | Path) -> None:
        self._db_path = str(db_path)
        with self._conn() as c:
            c.executescript(_SCHEMA)

    def _conn(self) -> sqlite3.Connection:
        c = sqlite3.connect(self._db_path, timeout=300.0, isolation_level=None)
        c.execute("PRAGMA journal_mode=WAL;")
        c.execute("PRAGMA busy_timeout=300000;")
        return c

    def get_cluster_for_workflow(self, workflow_id: str) -> WorkflowCluster | None:
        with self._conn() as c:
            rows = c.execute("SELECT cluster_id, role, member_ids_json, template_id, centroid_signature FROM cluster_templates").fetchall()
        for r in rows:
            members = json.loads(r[2])
            if workflow_id in members:
                return WorkflowCluster(
                    cluster_id=r[0],
                    role=r[1],
                    member_workflow_ids=tuple(members),
                    template_id=r[3],
                    centroid_signature=r[4] or "",
                )
        return None

    def list_clusters_for_role(self, role: str) -> list[WorkflowCluster]:
        with self._conn() as c:
            rows = c.execute(
                "SELECT cluster_id, role, member_ids_json, template_id, centroid_signature "
                "FROM cluster_templates WHERE role=?",
                (role,),
            ).fetchall()
        return [
            WorkflowCluster(
                cluster_id=r[0],
                role=r[1],
                member_workflow_ids=tuple(json.loads(r[2])),
                template_id=r[3],
                centroid_signature=r[4] or "",
            )
            for r in rows
        ]

    def save(self, cluster: WorkflowCluster) -> None:
        with self._conn() as c:
            c.execute(
                "INSERT INTO cluster_templates "
                "(cluster_id, role, member_ids_json, template_id, centroid_signature) "
                "VALUES (?,?,?,?,?) "
                "ON CONFLICT(cluster_id) DO UPDATE SET "
                "role=excluded.role, member_ids_json=excluded.member_ids_json, "
                "template_id=excluded.template_id, "
                "centroid_signature=excluded.centroid_signature",
                (
                    cluster.cluster_id,
                    cluster.role,
                    json.dumps(list(cluster.member_workflow_ids)),
                    cluster.template_id,
                    cluster.centroid_signature,
                ),
            )
