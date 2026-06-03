"""Graph primitives — operations over the workflow DAG.

All primitives are pure functions over the IR (Workflow / Step / Edge).
"""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.edge import Edge
from workflow_mutation.domain.value_objects.step import Step


def topological_order(w: Workflow) -> list[Step]:
    """Return steps in topological order (delegates to Workflow's accessor)."""
    return w.topological_order()


def find_independent_paths(w: Workflow) -> list[list[str]]:
    """Find maximal chains of steps with no branching.

    Returns a list of paths, each a list of step IDs. Useful for
    `parallelize_independent`: paths with no shared dependencies can run in
    parallel.
    """
    # Build adjacency
    adj: dict[str, list[str]] = {s.id: [] for s in w.steps}
    in_degree: dict[str, int] = {s.id: 0 for s in w.steps}
    for s in w.steps:
        for p in s.prerequisites:
            adj[p].append(s.id)
            in_degree[s.id] += 1
    for e in w.edges:
        if e.kind == "temporal":
            adj[e.from_id].append(e.to_id)
            in_degree[e.to_id] += 1

    # Find roots (in_degree 0) and follow each as a linear path
    paths: list[list[str]] = []
    visited: set[str] = set()
    for root_id in [sid for sid, d in in_degree.items() if d == 0]:
        if root_id in visited:
            continue
        path = [root_id]
        visited.add(root_id)
        cur = root_id
        while len(adj[cur]) == 1 and adj[cur][0] not in visited:
            cur = adj[cur][0]
            path.append(cur)
            visited.add(cur)
        paths.append(path)
    return paths


def find_articulation_points(w: Workflow) -> set[str]:
    """Step IDs whose removal would disconnect the DAG.

    These are "load-bearing" steps; mutations should be wary of removing them.
    Implemented via Tarjan's algorithm.
    """
    adj: dict[str, list[str]] = {s.id: [] for s in w.steps}
    for s in w.steps:
        for p in s.prerequisites:
            adj[p].append(s.id)
            adj[s.id].append(p)
    for e in w.edges:
        adj[e.from_id].append(e.to_id)
        adj[e.to_id].append(e.from_id)

    visited: set[str] = set()
    disc: dict[str, int] = {}
    low: dict[str, int] = {}
    parent: dict[str, str | None] = {}
    ap: set[str] = set()
    timer = [0]

    def dfs(u: str) -> None:
        visited.add(u)
        disc[u] = low[u] = timer[0]
        timer[0] += 1
        children = 0
        for v in adj[u]:
            if v not in visited:
                children += 1
                parent[v] = u
                dfs(v)
                low[u] = min(low[u], low[v])
                if parent.get(u) is None and children > 1:
                    ap.add(u)
                if parent.get(u) is not None and low[v] >= disc[u]:
                    ap.add(u)
            elif v != parent.get(u):
                low[u] = min(low[u], disc[v])

    for s in w.steps:
        if s.id not in visited:
            parent[s.id] = None
            dfs(s.id)

    return ap


def has_cycle(w: Workflow) -> bool:
    """Detect whether the workflow's DAG has a cycle. Used by tests / validators."""
    # The Workflow validator already rejects cycles at construction; this
    # primitive is for ad-hoc analysis (e.g., during mutation construction
    # before committing to a new Workflow instance).
    in_degree: dict[str, int] = {s.id: 0 for s in w.steps}
    for s in w.steps:
        for _ in s.prerequisites:
            in_degree[s.id] += 1
    for e in w.edges:
        if e.kind == "temporal":
            in_degree[e.to_id] += 1
    queue = [sid for sid, d in in_degree.items() if d == 0]
    visited = 0
    by_id: dict[str, Edge] = {}  # unused; placeholder
    _ = by_id
    step_map = {s.id: s for s in w.steps}
    while queue:
        node = queue.pop(0)
        visited += 1
        for s in w.steps:
            if node in s.prerequisites:
                in_degree[s.id] -= 1
                if in_degree[s.id] == 0:
                    queue.append(s.id)
        for e in w.edges:
            if e.kind == "temporal" and e.from_id == node:
                in_degree[e.to_id] -= 1
                if in_degree[e.to_id] == 0:
                    queue.append(e.to_id)
    _ = step_map
    return visited != len(w.steps)
