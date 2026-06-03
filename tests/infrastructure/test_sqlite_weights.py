"""Tests for SqliteWeightsRepository."""

from __future__ import annotations

from pathlib import Path

from workflow_mutation.infrastructure.persistence.sqlite.weights_repository import (
    SqliteWeightsRepository,
)


def test_get_unknown_returns_uniform_prior(tmp_path: Path) -> None:
    repo = SqliteWeightsRepository(tmp_path / "w.db")
    p = repo.get("never_seen")
    assert (p.alpha, p.beta, p.n_samples) == (1.0, 1.0, 0)
    assert p.mean == 0.5


def test_update_success_increments_alpha(tmp_path: Path) -> None:
    repo = SqliteWeightsRepository(tmp_path / "w.db")
    p1 = repo.update("m", success=True)
    p2 = repo.update("m", success=True)
    assert p1.alpha == 2.0 and p1.beta == 1.0
    assert p2.alpha == 3.0 and p2.beta == 1.0
    assert p2.n_samples == 2


def test_update_failure_increments_beta(tmp_path: Path) -> None:
    repo = SqliteWeightsRepository(tmp_path / "w.db")
    p = repo.update("m", success=False)
    assert p.beta == 2.0
    assert p.alpha == 1.0


def test_list_all_returns_every_posterior(tmp_path: Path) -> None:
    repo = SqliteWeightsRepository(tmp_path / "w.db")
    repo.update("a", success=True)
    repo.update("b", success=False)
    rows = repo.list_all()
    assert {r.mutation_name for r in rows} == {"a", "b"}
