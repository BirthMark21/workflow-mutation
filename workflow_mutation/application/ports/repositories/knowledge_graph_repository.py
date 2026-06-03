"""Port — heterogeneous workflow knowledge graph."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol, runtime_checkable

NodeType = Literal["employee", "workflow", "tool", "time_bucket", "department", "tenant"]


@dataclass(frozen=True)
class KgNode:
    id: str
    type: NodeType
    properties: dict[str, str]


@dataclass(frozen=True)
class KgEdge:
    from_id: str
    to_id: str
    kind: str
    weight: float = 1.0


@runtime_checkable
class KnowledgeGraphRepository(Protocol):
    def upsert_node(self, node: KgNode) -> None: ...
    def upsert_edge(self, edge: KgEdge) -> None: ...
    def get_node(self, node_id: str) -> KgNode | None: ...
    def neighbors(self, node_id: str, *, edge_kind: str | None = None) -> list[KgNode]: ...
    def shortest_path(self, from_id: str, to_id: str) -> list[str]: ...
