"""One-call facade — `mutate_all(...)` runs the whole pipeline.

Hides composition root + autodiscover + bulk loop + readiness scoring
behind a single function. Returns a BulkReport with everything you need.

Usage:
    from workflow_mutation import mutate_all
    report = mutate_all("data/workflows.db")
    print(report.summary())
    report.to_csv("data/result.csv")
"""

from __future__ import annotations

import csv
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path

from workflow_mutation.application.commands.mutate_workflow_command import (
    MutateWorkflowCommand,
)
from workflow_mutation.composition_root import build_for_runtime
from workflow_mutation.domain.services.agent_readiness_evaluator import (
    AgentReadinessEvaluator,
)
from workflow_mutation.registry import autodiscover, get as get_mutation


@dataclass(frozen=True)
class WorkflowResult:
    workflow_id: str
    name: str
    source_user: str
    steps_before: int
    steps_after: int
    delta: int
    agent_ready_before: float
    agent_ready_after: float
    agent_ready_missing: tuple[str, ...]
    applied: tuple[str, ...]
    pending_approval: tuple[str, ...]
    mutation_run_id: str


@dataclass(frozen=True)
class BulkReport:
    """Everything mutate_all() produces, in one immutable object."""

    policy_name: str
    workflows_processed: int
    workflows_with_apply: int
    workflows_with_pending: int
    steps_before: int
    steps_after: int
    step_reduction_pct: float
    agent_ready_before_avg: float
    agent_ready_after_avg: float
    workflows_lifted: int
    applied_mutation_counts: dict[str, int]
    pending_mutation_counts: dict[str, int]
    hash_chain_ok: bool
    hash_chain_bad_rows: tuple[int, ...]
    workflows: tuple[WorkflowResult, ...] = field(default_factory=tuple)

    def summary(self) -> str:
        """One-screen human-readable summary."""
        lines = [
            "=" * 72,
            f"Bulk mutation summary  (policy={self.policy_name})",
            "=" * 72,
            f"  workflows processed:                {self.workflows_processed}",
            f"  workflows w/ ≥1 applied mutation:   {self.workflows_with_apply}",
            f"  workflows w/ ≥1 pending approval:   {self.workflows_with_pending}",
            f"  total steps BEFORE:                 {self.steps_before}",
            f"  total steps AFTER:                  {self.steps_after}",
            f"  step reduction:                     "
            f"{self.steps_before - self.steps_after}  ({self.step_reduction_pct:.1f}%)",
            f"  provenance hash chain:              "
            f"{'OK' if self.hash_chain_ok else f'BROKEN {list(self.hash_chain_bad_rows)}'}",
            "",
            "AGENT-READINESS (out of 6 — fit for agent building):",
            f"  avg score BEFORE:                   "
            f"{self.agent_ready_before_avg:.2f} / 6  "
            f"({self.agent_ready_before_avg / 6 * 100:.0f}%)",
            f"  avg score AFTER:                    "
            f"{self.agent_ready_after_avg:.2f} / 6  "
            f"({self.agent_ready_after_avg / 6 * 100:.0f}%)",
            f"  workflows lifted by ≥1 dimension:   "
            f"{self.workflows_lifted} / {self.workflows_processed}",
            "",
        ]
        if self.applied_mutation_counts:
            lines.append("Applied mutations:")
            for name, n in sorted(
                self.applied_mutation_counts.items(), key=lambda kv: -kv[1]
            ):
                lines.append(f"  - {name:<28}  {n}")
            lines.append("")
        if self.pending_mutation_counts:
            lines.append("Pending approval (medium/high risk):")
            for name, n in sorted(
                self.pending_mutation_counts.items(), key=lambda kv: -kv[1]
            ):
                lines.append(f"  - {name:<28}  {n}")
            lines.append("")
        return "\n".join(lines)

    def to_csv(self, path: str | Path) -> None:
        """Write per-workflow rows to CSV."""
        if not self.workflows:
            return
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        rows = [asdict(w) for w in self.workflows]
        for r in rows:
            r["applied"] = ",".join(r["applied"])
            r["pending_approval"] = ",".join(r["pending_approval"])
            r["agent_ready_missing"] = ",".join(r["agent_ready_missing"])
        with path.open("w", newline="", encoding="utf-8") as fp:
            writer = csv.DictWriter(fp, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)


def mutate_all(
    workflows_db: str | Path,
    *,
    mutations_db: str | Path = "data/mutations.db",
    policy: str = "standard",
    limit: int | None = None,
    dry_run: bool = False,
    reset: bool = False,
) -> BulkReport:
    """Mutate every workflow in `workflows_db` under `policy`.

    Args:
        workflows_db: Path to the source workflows DB (read-only).
        mutations_db: Path where hash-chained provenance is written.
        policy: One of `safe_only` / `standard` / `aggressive` / `audit_only`.
        limit: Process only the first N workflows (None = all).
        dry_run: If True, plan + apply in-memory; no provenance writes.
        reset: If True, delete `mutations_db` first for a fresh hash chain.

    Returns:
        BulkReport — call `.summary()` for human output, `.to_csv(path)`
        for a per-workflow file, or read fields directly.

    Example:
        from workflow_mutation import mutate_all
        report = mutate_all("data/workflows.db", policy="standard", reset=True)
        print(report.summary())
        report.to_csv("data/result.csv")
    """
    if reset:
        for suffix in ("", "-wal", "-shm"):
            p = Path(str(mutations_db) + suffix)
            if p.exists():
                p.unlink()

    autodiscover()
    app = build_for_runtime(
        matebackend_workflows_db_path=workflows_db,
        mutations_db_path=mutations_db,
    )

    ids = app.workflow_repo.list_ids(limit=limit)
    evaluator = AgentReadinessEvaluator()

    applied_counts: Counter[str] = Counter()
    pending_counts: Counter[str] = Counter()
    total_before = 0
    total_after = 0
    total_readiness_before = 0.0
    total_readiness_after = 0.0
    lifted = 0
    workflows_with_apply = 0
    workflows_with_pending = 0
    workflow_rows: list[WorkflowResult] = []

    for wid in ids:
        wf_before = app.workflow_repo.get(wid)
        steps_before = len(wf_before.steps)
        total_before += steps_before

        result = app.mutate_workflow.execute(
            MutateWorkflowCommand(
                workflow_id=wid, policy_name=policy, dry_run=dry_run
            )
        )

        applied: list[str] = []
        pending: list[str] = []
        for item in result.apply_report.items:
            if item.status == "applied":
                applied.append(item.mutation_name)
                applied_counts[item.mutation_name] += 1
            elif item.status == "pending_approval":
                pending.append(item.mutation_name)
                pending_counts[item.mutation_name] += 1

        # Replay applied mutations in-memory for the readiness score
        wf_after = wf_before
        for name in applied:
            cls = get_mutation(name)
            instance = cls()
            ms = instance.detect(wf_after)
            if not ms:
                continue
            res = instance.apply(wf_after, ms[0])
            wf_after = res.after

        steps_after = len(wf_after.steps)
        total_after += steps_after

        r_before = evaluator.evaluate(wf_before)
        r_after = evaluator.evaluate(wf_after)
        total_readiness_before += r_before.total
        total_readiness_after += r_after.total
        if r_after.total > r_before.total:
            lifted += 1

        if applied:
            workflows_with_apply += 1
        if pending:
            workflows_with_pending += 1

        workflow_rows.append(
            WorkflowResult(
                workflow_id=wid,
                name=wf_before.name,
                source_user=wf_before.source_user,
                steps_before=steps_before,
                steps_after=steps_after,
                delta=steps_before - steps_after,
                agent_ready_before=r_before.total,
                agent_ready_after=r_after.total,
                agent_ready_missing=r_after.missing,
                applied=tuple(applied),
                pending_approval=tuple(pending),
                mutation_run_id=result.mutation_run_id,
            )
        )

    chain_ok, bad = (True, []) if dry_run else app.provenance_repo.verify_chain()
    n = max(len(ids), 1)

    return BulkReport(
        policy_name=policy,
        workflows_processed=len(ids),
        workflows_with_apply=workflows_with_apply,
        workflows_with_pending=workflows_with_pending,
        steps_before=total_before,
        steps_after=total_after,
        step_reduction_pct=(
            (total_before - total_after) / total_before * 100 if total_before else 0.0
        ),
        agent_ready_before_avg=total_readiness_before / n,
        agent_ready_after_avg=total_readiness_after / n,
        workflows_lifted=lifted,
        applied_mutation_counts=dict(applied_counts),
        pending_mutation_counts=dict(pending_counts),
        hash_chain_ok=chain_ok,
        hash_chain_bad_rows=tuple(bad),
        workflows=tuple(workflow_rows),
    )
