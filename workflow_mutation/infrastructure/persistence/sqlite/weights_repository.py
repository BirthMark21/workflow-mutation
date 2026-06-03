"""SqliteWeightsRepository — Bayesian Beta posteriors per (mutation, context)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from workflow_mutation.application.ports.repositories.weights_repository import (
    BetaPosterior,
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS mutation_weights (
    mutation_name TEXT NOT NULL,
    context_key   TEXT NOT NULL DEFAULT '',
    alpha         REAL NOT NULL DEFAULT 1.0,
    beta          REAL NOT NULL DEFAULT 1.0,
    n_samples     INTEGER NOT NULL DEFAULT 0,
    updated_at    TEXT,
    PRIMARY KEY (mutation_name, context_key)
);
"""


class SqliteWeightsRepository:
    """Persistent Beta posterior store. WAL + busy_timeout for concurrent reads."""

    def __init__(self, db_path: str | Path) -> None:
        self._db_path = str(db_path)
        self._ensure_schema()

    def _conn(self) -> sqlite3.Connection:
        c = sqlite3.connect(self._db_path, timeout=300.0, isolation_level=None)
        c.execute("PRAGMA journal_mode=WAL;")
        c.execute("PRAGMA synchronous=NORMAL;")
        c.execute("PRAGMA busy_timeout=300000;")
        return c

    def _ensure_schema(self) -> None:
        with self._conn() as c:
            c.executescript(_SCHEMA)

    def get(self, mutation_name: str, context_key: str = "") -> BetaPosterior:
        with self._conn() as c:
            row = c.execute(
                "SELECT alpha, beta, n_samples FROM mutation_weights "
                "WHERE mutation_name=? AND context_key=?",
                (mutation_name, context_key),
            ).fetchone()
        if row is None:
            return BetaPosterior(
                mutation_name=mutation_name,
                context_key=context_key,
                alpha=1.0,
                beta=1.0,
                n_samples=0,
            )
        return BetaPosterior(
            mutation_name=mutation_name,
            context_key=context_key,
            alpha=row[0],
            beta=row[1],
            n_samples=row[2],
        )

    def update(
        self, mutation_name: str, *, context_key: str = "", success: bool
    ) -> BetaPosterior:
        cur = self.get(mutation_name, context_key)
        new = BetaPosterior(
            mutation_name=mutation_name,
            context_key=context_key,
            alpha=cur.alpha + (1.0 if success else 0.0),
            beta=cur.beta + (0.0 if success else 1.0),
            n_samples=cur.n_samples + 1,
        )
        with self._conn() as c:
            c.execute(
                "INSERT INTO mutation_weights "
                "(mutation_name, context_key, alpha, beta, n_samples) "
                "VALUES (?,?,?,?,?) "
                "ON CONFLICT(mutation_name, context_key) DO UPDATE SET "
                "alpha=excluded.alpha, beta=excluded.beta, n_samples=excluded.n_samples",
                (
                    new.mutation_name,
                    new.context_key,
                    new.alpha,
                    new.beta,
                    new.n_samples,
                ),
            )
        return new

    def list_all(self) -> list[BetaPosterior]:
        with self._conn() as c:
            rows = c.execute(
                "SELECT mutation_name, context_key, alpha, beta, n_samples "
                "FROM mutation_weights"
            ).fetchall()
        return [
            BetaPosterior(
                mutation_name=r[0],
                context_key=r[1],
                alpha=r[2],
                beta=r[3],
                n_samples=r[4],
            )
            for r in rows
        ]


