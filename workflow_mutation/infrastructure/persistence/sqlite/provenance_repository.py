"""SqliteProvenanceRepository — append-only hash-chained log in mutations.db.

Implements application.ports.repositories.ProvenanceRepository.

Hash chain: row_hash = sha256(canonical(content) || prev_hash). Tamper-evident;
verify_chain() recomputes and reports bad row IDs.

Pragmas: WAL, synchronous=NORMAL, busy_timeout=300s, autocommit-style.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any

from workflow_mutation.application.ports.repositories.provenance_repository import (
    ProvenanceEntry,
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS workflow_mutations (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    prev_hash       TEXT NOT NULL,
    row_hash        TEXT NOT NULL,
    mutation_run_id TEXT NOT NULL,
    workflow_id     TEXT NOT NULL,
    source_pdd_id   TEXT,
    mutation_name   TEXT NOT NULL,
    mutation_version TEXT NOT NULL,
    match_site_json TEXT NOT NULL,
    status          TEXT NOT NULL,
    diff_json       TEXT NOT NULL,
    rationale       TEXT NOT NULL,
    numeric_evidence_json TEXT,
    confidence_raw  REAL,
    confidence_calibrated REAL,
    weight_at_apply REAL,
    tier1_passed    INTEGER NOT NULL,
    tier2_passed    INTEGER NOT NULL,
    tier2_failure_reasons_json TEXT,
    heuristic_score REAL,
    cluster_id      TEXT,
    peer_consensus_score REAL,
    approved_by     TEXT,
    approved_at     TEXT,
    applied_at      TEXT NOT NULL,
    supersedes      INTEGER,
    FOREIGN KEY (supersedes) REFERENCES workflow_mutations(id)
);
CREATE INDEX IF NOT EXISTS idx_wm_workflow_id ON workflow_mutations(workflow_id);
CREATE INDEX IF NOT EXISTS idx_wm_run_id ON workflow_mutations(mutation_run_id);
CREATE INDEX IF NOT EXISTS idx_wm_status ON workflow_mutations(status);
CREATE INDEX IF NOT EXISTS idx_wm_applied_at ON workflow_mutations(applied_at DESC);
"""

_GENESIS_HASH = "0" * 64


def _content_hash(payload: dict[str, Any], prev_hash: str) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    h = hashlib.sha256()
    h.update(canonical.encode("utf-8"))
    h.update(prev_hash.encode("utf-8"))
    return h.hexdigest()


class SqliteProvenanceRepository:
    """SQLite-backed hash-chained provenance log."""

    def __init__(self, db_path: str | Path) -> None:
        self._db_path = Path(db_path)
        self._init_schema()

    # ---- private helpers ----

    def _open(self) -> sqlite3.Connection:
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self._db_path), timeout=300)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("PRAGMA busy_timeout=300000")
        conn.execute("PRAGMA temp_store=MEMORY")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_schema(self) -> None:
        conn = self._open()
        try:
            conn.executescript(_SCHEMA)
            conn.commit()
        finally:
            conn.close()

    def _last_hash(self, conn: sqlite3.Connection) -> str:
        row = conn.execute(
            "SELECT row_hash FROM workflow_mutations ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return row[0] if row else _GENESIS_HASH

    # ---- port methods ----

    def append(self, entry: dict[str, Any]) -> int:
        conn = self._open()
        try:
            prev = self._last_hash(conn)
            applied_at = str(entry["applied_at"])
            payload = {
                "mutation_run_id": entry["mutation_run_id"],
                "workflow_id": entry["workflow_id"],
                "mutation_name": entry["mutation_name"],
                "mutation_version": entry["mutation_version"],
                "match_site": entry["match_site"],
                "status": entry["status"],
                "diff": entry["diff"],
                "rationale": entry["rationale"],
                "confidence_raw": entry.get("confidence_raw"),
                "confidence_calibrated": entry.get("confidence_calibrated"),
                "weight_at_apply": entry.get("weight_at_apply"),
                "tier1_passed": bool(entry["tier1_passed"]),
                "tier2_passed": bool(entry["tier2_passed"]),
                "tier2_failure_reasons": list(entry.get("tier2_failure_reasons", [])),
                "heuristic_score": entry.get("heuristic_score"),
                "numeric_evidence": dict(entry.get("numeric_evidence", {})),
                "source_pdd_id": entry.get("source_pdd_id"),
                "cluster_id": entry.get("cluster_id"),
                "peer_consensus_score": entry.get("peer_consensus_score"),
                "approved_by": entry.get("approved_by"),
                "approved_at": entry.get("approved_at"),
                "supersedes": entry.get("supersedes"),
                "applied_at": applied_at,
            }
            row_hash = _content_hash(payload, prev)
            cur = conn.execute(
                """
                INSERT INTO workflow_mutations (
                    prev_hash, row_hash, mutation_run_id, workflow_id, source_pdd_id,
                    mutation_name, mutation_version, match_site_json, status, diff_json,
                    rationale, numeric_evidence_json, confidence_raw, confidence_calibrated,
                    weight_at_apply, tier1_passed, tier2_passed, tier2_failure_reasons_json,
                    heuristic_score, cluster_id, peer_consensus_score, approved_by,
                    approved_at, applied_at, supersedes
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    prev,
                    row_hash,
                    payload["mutation_run_id"],
                    payload["workflow_id"],
                    payload["source_pdd_id"],
                    payload["mutation_name"],
                    payload["mutation_version"],
                    json.dumps(payload["match_site"], sort_keys=True, ensure_ascii=False),
                    payload["status"],
                    json.dumps(payload["diff"], sort_keys=True, ensure_ascii=False),
                    payload["rationale"],
                    json.dumps(payload["numeric_evidence"], sort_keys=True, ensure_ascii=False),
                    payload["confidence_raw"],
                    payload["confidence_calibrated"],
                    payload["weight_at_apply"],
                    int(payload["tier1_passed"]),
                    int(payload["tier2_passed"]),
                    json.dumps(payload["tier2_failure_reasons"], ensure_ascii=False),
                    payload["heuristic_score"],
                    payload["cluster_id"],
                    payload["peer_consensus_score"],
                    payload["approved_by"],
                    payload["approved_at"],
                    payload["applied_at"],
                    payload["supersedes"],
                ),
            )
            conn.commit()
            return cur.lastrowid or 0
        finally:
            conn.close()

    def get(self, entry_id: int) -> ProvenanceEntry | None:
        conn = self._open()
        conn.row_factory = sqlite3.Row
        try:
            row = conn.execute(
                "SELECT * FROM workflow_mutations WHERE id=?", (entry_id,)
            ).fetchone()
            return _row_to_entry(row) if row else None
        finally:
            conn.close()

    def list_for_workflow(self, workflow_id: str) -> list[ProvenanceEntry]:
        conn = self._open()
        conn.row_factory = sqlite3.Row
        try:
            rows = conn.execute(
                "SELECT * FROM workflow_mutations WHERE workflow_id=? ORDER BY id",
                (workflow_id,),
            ).fetchall()
            return [_row_to_entry(r) for r in rows]
        finally:
            conn.close()

    def verify_chain(self) -> tuple[bool, list[int]]:
        conn = self._open()
        conn.row_factory = sqlite3.Row
        bad: list[int] = []
        try:
            rows = conn.execute(
                "SELECT * FROM workflow_mutations ORDER BY id"
            ).fetchall()
            for r in rows:
                payload = {
                    "mutation_run_id": r["mutation_run_id"],
                    "workflow_id": r["workflow_id"],
                    "mutation_name": r["mutation_name"],
                    "mutation_version": r["mutation_version"],
                    "match_site": json.loads(r["match_site_json"]),
                    "status": r["status"],
                    "diff": json.loads(r["diff_json"]),
                    "rationale": r["rationale"],
                    "confidence_raw": r["confidence_raw"],
                    "confidence_calibrated": r["confidence_calibrated"],
                    "weight_at_apply": r["weight_at_apply"],
                    "tier1_passed": bool(r["tier1_passed"]),
                    "tier2_passed": bool(r["tier2_passed"]),
                    "tier2_failure_reasons": json.loads(r["tier2_failure_reasons_json"] or "[]"),
                    "heuristic_score": r["heuristic_score"],
                    "numeric_evidence": json.loads(r["numeric_evidence_json"] or "{}"),
                    "source_pdd_id": r["source_pdd_id"],
                    "cluster_id": r["cluster_id"],
                    "peer_consensus_score": r["peer_consensus_score"],
                    "approved_by": r["approved_by"],
                    "approved_at": r["approved_at"],
                    "supersedes": r["supersedes"],
                    "applied_at": r["applied_at"],
                }
                expected = _content_hash(payload, r["prev_hash"])
                if expected != r["row_hash"]:
                    bad.append(int(r["id"]))
            return (len(bad) == 0, bad)
        finally:
            conn.close()


def _row_to_entry(row: sqlite3.Row) -> ProvenanceEntry:
    return ProvenanceEntry(
        id=int(row["id"]),
        prev_hash=str(row["prev_hash"]),
        row_hash=str(row["row_hash"]),
        mutation_run_id=str(row["mutation_run_id"]),
        workflow_id=str(row["workflow_id"]),
        mutation_name=str(row["mutation_name"]),
        mutation_version=str(row["mutation_version"]),
        match_site=json.loads(row["match_site_json"]),
        status=str(row["status"]),
        diff=json.loads(row["diff_json"]),
        rationale=str(row["rationale"]),
        confidence_raw=row["confidence_raw"],
        confidence_calibrated=row["confidence_calibrated"],
        weight_at_apply=row["weight_at_apply"],
        tier1_passed=bool(row["tier1_passed"]),
        tier2_passed=bool(row["tier2_passed"]),
        tier2_failure_reasons=json.loads(row["tier2_failure_reasons_json"] or "[]"),
        heuristic_score=row["heuristic_score"],
        numeric_evidence=json.loads(row["numeric_evidence_json"] or "{}"),
        source_pdd_id=row["source_pdd_id"],
        cluster_id=row["cluster_id"],
        peer_consensus_score=row["peer_consensus_score"],
        approved_by=row["approved_by"],
        approved_at=row["approved_at"],
        applied_at=str(row["applied_at"]),
        supersedes=row["supersedes"],
    )
