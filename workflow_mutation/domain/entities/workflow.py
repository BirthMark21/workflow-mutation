"""Workflow — aggregate root entity.

The Workflow is the central entity in the domain. It has identity (a
`WorkflowId`) and a lifetime that spans extraction → many mutation passes →
archival.

As an aggregate root it owns:
- its Steps (value objects)
- its Edges (value objects)
- its Trigger, parameters, OutputSpec, EffectSpec

External code never touches Steps directly; all changes go through the
Workflow (via with_steps(), with_steps_and_edges() etc.). The aggregate
enforces DAG invariants (no cycles, all prerequisites valid).

Even though the Workflow has identity (by id), the API exposed here is
immutable: every mutator returns a *new* Workflow instance. This matches the
"functional core, imperative shell" pattern — the entity's lifecycle is
modeled by a sequence of immutable snapshots, with repositories handling
persistence of those snapshots.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from workflow_mutation.domain.value_objects.edge import Edge
from workflow_mutation.domain.value_objects.effect_spec import EffectSpec
from workflow_mutation.domain.value_objects.output_spec import OutputSpec
from workflow_mutation.domain.value_objects.step import Step
from workflow_mutation.domain.value_objects.trigger import Trigger
from workflow_mutation.domain.value_objects.workflow_parameter import WorkflowParameter


class Workflow(BaseModel):
    """Aggregate root. Immutable snapshot."""

    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    goal: str
    source_user: str
    source_pdd_id: str | None = None

    trigger: Trigger = Trigger()
    parameters: tuple[WorkflowParameter, ...] = ()

    steps: tuple[Step, ...] = ()
    edges: tuple[Edge, ...] = ()

    output_spec: tuple[OutputSpec, ...] = ()
    effect_set: tuple[EffectSpec, ...] = ()

    metadata: dict[str, Any] = Field(default_factory=dict)

    # ---- Aggregate invariants ----

    @model_validator(mode="after")
    def _check_aggregate_invariants(self) -> Workflow:
        step_ids = {s.id for s in self.steps}

        if len(step_ids) != len(self.steps):
            raise ValueError("duplicate step IDs in workflow")

        for s in self.steps:
            for p in s.prerequisites:
                if p not in step_ids:
                    raise ValueError(
                        f"step {s.id} references missing prerequisite {p}"
                    )

        for e in self.edges:
            if e.from_id not in step_ids:
                raise ValueError(f"edge from_id {e.from_id} not in steps")
            if e.to_id not in step_ids:
                raise ValueError(f"edge to_id {e.to_id} not in steps")

        # Kahn's algorithm for cycle detection (considers prerequisites + temporal edges)
        in_degree: dict[str, int] = {sid: 0 for sid in step_ids}
        adj: dict[str, list[str]] = {sid: [] for sid in step_ids}
        for s in self.steps:
            for p in s.prerequisites:
                adj[p].append(s.id)
                in_degree[s.id] += 1
        for e in self.edges:
            if e.kind == "temporal" and e.to_id not in adj[e.from_id]:
                adj[e.from_id].append(e.to_id)
                in_degree[e.to_id] += 1

        queue = [sid for sid, deg in in_degree.items() if deg == 0]
        visited = 0
        while queue:
            node = queue.pop(0)
            visited += 1
            for nb in adj[node]:
                in_degree[nb] -= 1
                if in_degree[nb] == 0:
                    queue.append(nb)
        if visited != len(step_ids):
            raise ValueError("workflow DAG has a cycle")

        return self

    # ---- Read accessors (no mutation) ----

    def step_by_id(self, sid: str) -> Step:
        for s in self.steps:
            if s.id == sid:
                return s
        raise KeyError(sid)

    def topological_order(self) -> list[Step]:
        """Return steps in topological order."""
        in_degree: dict[str, int] = {s.id: 0 for s in self.steps}
        for s in self.steps:
            for _ in s.prerequisites:
                in_degree[s.id] = in_degree.get(s.id, 0) + 1
        for e in self.edges:
            if e.kind == "temporal":
                in_degree[e.to_id] = in_degree.get(e.to_id, 0) + 1
        by_id = {s.id: s for s in self.steps}
        out: list[Step] = []
        queue = [sid for sid, d in in_degree.items() if d == 0]
        while queue:
            node = queue.pop(0)
            out.append(by_id[node])
            for s in self.steps:
                if node in s.prerequisites:
                    in_degree[s.id] -= 1
                    if in_degree[s.id] == 0:
                        queue.append(s.id)
        return out

    # ---- Immutable updates (return new aggregate) ----

    def with_steps(self, steps: tuple[Step, ...]) -> Workflow:
        return self.model_copy(update={"steps": steps})

    def with_steps_and_edges(
        self, steps: tuple[Step, ...], edges: tuple[Edge, ...]
    ) -> Workflow:
        return self.model_copy(update={"steps": steps, "edges": edges})

    def with_trigger(self, trigger: Trigger) -> Workflow:
        return self.model_copy(update={"trigger": trigger})
