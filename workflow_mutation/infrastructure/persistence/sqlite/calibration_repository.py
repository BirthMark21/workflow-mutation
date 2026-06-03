"""SqliteCalibrationRepository — isotonic calibration curves per mutation."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from workflow_mutation.application.ports.repositories.calibration_repository import (
    CalibrationCurve,
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS mutation_calibration (
    mutation_name     TEXT PRIMARY KEY,
    knots_raw_json    TEXT NOT NULL,
    knots_cal_json    TEXT NOT NULL,
    n_samples         INTEGER NOT NULL DEFAULT 0,
    ece               REAL NOT NULL DEFAULT 0.0,
    brier             REAL NOT NULL DEFAULT 0.0,
    updated_at        TEXT
);
"""


class SqliteCalibrationRepository:
    def __init__(self, db_path: str | Path) -> None:
        self._db_path = str(db_path)
        with self._conn() as c:
            c.executescript(_SCHEMA)

    def _conn(self) -> sqlite3.Connection:
        c = sqlite3.connect(self._db_path, timeout=300.0, isolation_level=None)
        c.execute("PRAGMA journal_mode=WAL;")
        c.execute("PRAGMA busy_timeout=300000;")
        return c

    def get(self, mutation_name: str) -> CalibrationCurve | None:
        with self._conn() as c:
            row = c.execute(
                "SELECT knots_raw_json, knots_cal_json, n_samples, ece, brier "
                "FROM mutation_calibration WHERE mutation_name=?",
                (mutation_name,),
            ).fetchone()
        if row is None:
            return None
        return CalibrationCurve(
            mutation_name=mutation_name,
            knots_raw=tuple(json.loads(row[0])),
            knots_calibrated=tuple(json.loads(row[1])),
            n_samples=row[2],
            ece=row[3],
            brier=row[4],
        )

    def save(self, curve: CalibrationCurve) -> None:
        with self._conn() as c:
            c.execute(
                "INSERT INTO mutation_calibration "
                "(mutation_name, knots_raw_json, knots_cal_json, n_samples, ece, brier) "
                "VALUES (?,?,?,?,?,?) "
                "ON CONFLICT(mutation_name) DO UPDATE SET "
                "knots_raw_json=excluded.knots_raw_json, "
                "knots_cal_json=excluded.knots_cal_json, "
                "n_samples=excluded.n_samples, ece=excluded.ece, brier=excluded.brier",
                (
                    curve.mutation_name,
                    json.dumps(list(curve.knots_raw)),
                    json.dumps(list(curve.knots_calibrated)),
                    curve.n_samples,
                    curve.ece,
                    curve.brier,
                ),
            )

    def list_all(self) -> list[CalibrationCurve]:
        with self._conn() as c:
            rows = c.execute(
                "SELECT mutation_name, knots_raw_json, knots_cal_json, "
                "n_samples, ece, brier FROM mutation_calibration"
            ).fetchall()
        return [
            CalibrationCurve(
                mutation_name=r[0],
                knots_raw=tuple(json.loads(r[1])),
                knots_calibrated=tuple(json.loads(r[2])),
                n_samples=r[3],
                ece=r[4],
                brier=r[5],
            )
            for r in rows
        ]
