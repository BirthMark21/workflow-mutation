"""SystemIdGenerator — real UUID adapter implementing application.ports.IdGenerator."""

from __future__ import annotations

from uuid import uuid4


class SystemIdGenerator:
    def new_uuid(self) -> str:
        return uuid4().hex

    def new_run_id(self) -> str:
        return f"mr-{uuid4().hex}"
