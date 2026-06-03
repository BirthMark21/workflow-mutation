"""VerifyChain use case — verify the provenance hash chain."""

from __future__ import annotations

from dataclasses import dataclass

from workflow_mutation.application.ports.repositories.provenance_repository import (
    ProvenanceRepository,
)
from workflow_mutation.application.queries.verify_chain_query import VerifyChainQuery


@dataclass(frozen=True)
class ChainIntegrityReport:
    ok: bool
    bad_row_ids: tuple[int, ...]


class VerifyChain:
    def __init__(self, *, provenance_repo: ProvenanceRepository) -> None:
        self._repo = provenance_repo

    def execute(self, query: VerifyChainQuery | None = None) -> ChainIntegrityReport:
        ok, bad = self._repo.verify_chain()
        return ChainIntegrityReport(ok=ok, bad_row_ids=tuple(bad))
