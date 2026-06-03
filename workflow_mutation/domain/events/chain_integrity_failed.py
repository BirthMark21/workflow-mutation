from __future__ import annotations

from workflow_mutation.domain.events.base import DomainEvent


class ChainIntegrityFailed(DomainEvent):
    """Provenance hash chain verification detected tampering / corruption.

    aggregate_id = first_bad_row_id (as string).
    """

    first_bad_row_id: int
    bad_row_count: int
    expected_hash: str = ""
    actual_hash: str = ""
