"""Edge — typed dependency between two Steps in the workflow DAG."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

EdgeKind = Literal["data", "temporal", "conditional"]


class Edge(BaseModel):
    """One directed edge: from_id -> to_id, with semantic kind.

    - data: output of from_id feeds an input of to_id
    - temporal: from_id must complete before to_id (no data dependency)
    - conditional: to_id executes only if from_id branches a certain way
    """

    model_config = ConfigDict(frozen=True)

    from_id: str
    to_id: str
    kind: EdgeKind = "data"
