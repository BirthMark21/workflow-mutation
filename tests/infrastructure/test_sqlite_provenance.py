"""Tests for SqliteProvenanceRepository — hash-chain integrity + roundtrip."""

from __future__ import annotations

from pathlib import Path

from workflow_mutation.infrastructure.persistence.sqlite.provenance_repository import (
    SqliteProvenanceRepository,
)


def _row(workflow_id: str = "wf-1", **kw):  # type: ignore[no-untyped-def]
    base = {
        "mutation_run_id": "mr-test-1",
        "workflow_id": workflow_id,
        "mutation_name": "remove_idle_gap",
        "mutation_version": "1.0.0",
        "match_site": {"step_ids": ["a", "b"]},
        "status": "applied",
        "diff": [{"op": "remove", "step_id": "a"}],
        "rationale": "test",
        "tier1_passed": True,
        "tier2_passed": True,
        "applied_at": "2026-06-03T00:00:00+00:00",
    }
    base.update(kw)
    return base


def test_append_get_roundtrip(tmp_path: Path) -> None:
    repo = SqliteProvenanceRepository(tmp_path / "mutations.db")
    new_id = repo.append(_row())
    assert new_id >= 1
    entry = repo.get(new_id)
    assert entry is not None
    assert entry.workflow_id == "wf-1"
    assert entry.mutation_name == "remove_idle_gap"
    assert entry.match_site == {"step_ids": ["a", "b"]}


def test_chain_integrity_intact(tmp_path: Path) -> None:
    repo = SqliteProvenanceRepository(tmp_path / "mutations.db")
    repo.append(_row())
    repo.append(_row(workflow_id="wf-2"))
    repo.append(_row(workflow_id="wf-3", status="rolled_back"))
    ok, bad = repo.verify_chain()
    assert ok
    assert bad == []


def test_list_for_workflow_filters(tmp_path: Path) -> None:
    repo = SqliteProvenanceRepository(tmp_path / "mutations.db")
    repo.append(_row(workflow_id="wf-A"))
    repo.append(_row(workflow_id="wf-B"))
    repo.append(_row(workflow_id="wf-A"))
    a_entries = repo.list_for_workflow("wf-A")
    assert len(a_entries) == 2
    b_entries = repo.list_for_workflow("wf-B")
    assert len(b_entries) == 1


def test_chain_detects_tampering(tmp_path: Path) -> None:
    """Manually corrupt one row's rationale and verify chain catches it."""
    import sqlite3

    repo = SqliteProvenanceRepository(tmp_path / "mutations.db")
    repo.append(_row())
    repo.append(_row(workflow_id="wf-2"))

    # Tamper directly with the SQLite file
    conn = sqlite3.connect(str(tmp_path / "mutations.db"))
    conn.execute("UPDATE workflow_mutations SET rationale='HACKED' WHERE id=1")
    conn.commit()
    conn.close()

    ok, bad = repo.verify_chain()
    assert not ok
    assert 1 in bad
