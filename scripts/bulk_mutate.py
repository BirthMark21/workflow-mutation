"""bulk_mutate — mutate every workflow in data/workflows.db and report the diff.

Usage (from the workflow_mutation/ repo root, inside the venv):

    python scripts/bulk_mutate.py
    python scripts/bulk_mutate.py --policy standard
    python scripts/bulk_mutate.py --policy aggressive --reset
    python scripts/bulk_mutate.py --csv data/bulk_report.csv

What it does:
    1. Counts steps in each workflow BEFORE
    2. Plans + applies mutations under the chosen policy
    3. Counts steps AFTER (only "applied" items reduce step count)
    4. Writes hash-chained provenance rows to data/mutations.db
    5. Prints a roll-up + per-mutation histogram
    6. Optionally exports a CSV with one row per workflow
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

from workflow_mutation import autodiscover, build_for_runtime
from workflow_mutation.application.commands.mutate_workflow_command import (
    MutateWorkflowCommand,
)
from workflow_mutation.application.commands.plan_mutations_command import (
    PlanMutationsCommand,
)
from workflow_mutation.domain.services.agent_readiness_evaluator import (
    AgentReadinessEvaluator,
)
from workflow_mutation.registry import get as get_mutation


def main() -> int:
    parser = argparse.ArgumentParser(description="Bulk-mutate every workflow.")
    parser.add_argument(
        "--workflows-db",
        default="data/workflows.db",
        help="Path to the workflows source DB (default: data/workflows.db)",
    )
    parser.add_argument(
        "--mutations-db",
        default="data/mutations.db",
        help="Path to the mutations provenance DB (default: data/mutations.db)",
    )
    parser.add_argument(
        "--policy",
        default="standard",
        choices=["safe_only", "standard", "aggressive", "audit_only"],
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete data/mutations.db before running (fresh hash chain).",
    )
    parser.add_argument(
        "--csv",
        default=None,
        help="Optional path to write a per-workflow CSV report.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Process only the first N workflows (for quick smoke tests).",
    )
    args = parser.parse_args()

    if args.reset:
        for suffix in ("", "-wal", "-shm"):
            p = Path(args.mutations_db + suffix)
            if p.exists():
                p.unlink()
                print(f"reset: deleted {p}")

    autodiscover()
    app = build_for_runtime(
        matebackend_workflows_db_path=args.workflows_db,
        mutations_db_path=args.mutations_db,
    )

    ids = app.workflow_repo.list_ids(limit=args.limit)
    print(f"processing {len(ids)} workflows under policy={args.policy!r}\n")

    # Tallies
    total_steps_before = 0
    total_steps_after = 0
    applied_counter: Counter[str] = Counter()
    pending_counter: Counter[str] = Counter()
    failed_counter: Counter[str] = Counter()
    workflows_with_any_apply = 0
    workflows_with_any_pending = 0
    rows: list[dict[str, object]] = []

    # Agent-readiness scoring
    readiness_evaluator = AgentReadinessEvaluator()
    total_readiness_before = 0.0
    total_readiness_after = 0.0
    readiness_lift_per_wf: list[float] = []

    for i, wid in enumerate(ids, 1):
        wf_before = app.workflow_repo.get(wid)
        steps_before = len(wf_before.steps)
        total_steps_before += steps_before

        # Plan (dry-run, no writes)
        plan = app.plan_mutations.execute(
            PlanMutationsCommand(workflow_id=wid, policy_name=args.policy)
        )

        # Apply for real
        result = app.mutate_workflow.execute(
            MutateWorkflowCommand(workflow_id=wid, policy_name=args.policy)
        )

        applied_names: list[str] = []
        pending_names: list[str] = []
        failed_names: list[str] = []
        for item in result.apply_report.items:
            if item.status == "applied":
                applied_names.append(item.mutation_name)
                applied_counter[item.mutation_name] += 1
            elif item.status == "pending_approval":
                pending_names.append(item.mutation_name)
                pending_counter[item.mutation_name] += 1
            else:
                failed_names.append(f"{item.mutation_name}:{item.status}")
                failed_counter[item.mutation_name] += 1

        # The use case now reports steps_before / steps_after per applied item.
        # The final step count = first item's steps_before if no applies,
        # else the last applied item's steps_after (chained through apply()).
        applied_items_with_steps = [
            it for it in result.apply_report.items if it.status == "applied"
        ]
        if applied_items_with_steps:
            steps_after = applied_items_with_steps[-1].steps_after
        else:
            steps_after = steps_before
        total_steps_after += steps_after

        if applied_names:
            workflows_with_any_apply += 1
        if pending_names:
            workflows_with_any_pending += 1

        # Replay applied mutations in-memory to get the AFTER workflow
        # (so we can score it for agent readiness). We rerun detect/apply
        # against a fresh copy. Deterministic; same input → same output.
        wf_after = wf_before
        for name in applied_names:
            cls = get_mutation(name)
            instance = cls()
            ms = instance.detect(wf_after)
            if not ms:
                continue
            res = instance.apply(wf_after, ms[0])
            wf_after = res.after

        # Score readiness before and after
        r_before = readiness_evaluator.evaluate(wf_before)
        r_after = readiness_evaluator.evaluate(wf_after)
        total_readiness_before += r_before.total
        total_readiness_after += r_after.total
        readiness_lift_per_wf.append(r_after.total - r_before.total)

        rows.append(
            {
                "workflow_id": wid,
                "name": wf_before.name,
                "source_user": wf_before.source_user,
                "steps_before": steps_before,
                "steps_after": steps_after,
                "delta": steps_before - steps_after,
                "agent_ready_before": r_before.total,
                "agent_ready_after": r_after.total,
                "agent_ready_missing": ",".join(r_after.missing),
                "applied": ",".join(applied_names),
                "pending_approval": ",".join(pending_names),
                "failed_or_other": ",".join(failed_names),
                "mutation_run_id": result.mutation_run_id,
            }
        )

        if i % 50 == 0:
            print(f"  ... {i}/{len(ids)}")

    # Verify provenance chain
    chain_ok, bad = app.provenance_repo.verify_chain()

    # Roll-up
    print()
    print("=" * 72)
    print(f"Bulk mutation summary  (policy={args.policy})")
    print("=" * 72)
    print(f"  workflows processed:                {len(ids)}")
    print(f"  workflows w/ ≥1 applied mutation:   {workflows_with_any_apply}")
    print(f"  workflows w/ ≥1 pending approval:   {workflows_with_any_pending}")
    print(f"  total steps BEFORE:                 {total_steps_before}")
    print(f"  total steps AFTER:                  {total_steps_after}")
    delta = total_steps_before - total_steps_after
    pct = (delta / total_steps_before * 100) if total_steps_before else 0
    print(f"  step reduction:                     {delta}  ({pct:.1f}%)")
    print(f"  provenance hash chain:              {'OK' if chain_ok else 'BROKEN ' + str(bad)}")
    print()
    # Agent readiness — the headline metric for "fit for agent building"
    n_wf = max(len(ids), 1)
    avg_before = total_readiness_before / n_wf
    avg_after = total_readiness_after / n_wf
    lifted = sum(1 for x in readiness_lift_per_wf if x > 0)
    print("AGENT-READINESS (score out of 6 — fit for agent building):")
    print(f"  avg score BEFORE:                   {avg_before:.2f} / 6  ({avg_before / 6 * 100:.0f}%)")
    print(f"  avg score AFTER:                    {avg_after:.2f} / 6  ({avg_after / 6 * 100:.0f}%)")
    print(f"  workflows lifted by ≥1 dimension:   {lifted} / {n_wf}")
    print()

    if applied_counter:
        print("Applied mutations:")
        for name, n in applied_counter.most_common():
            print(f"  - {name:<28}  {n}")
        print()

    if pending_counter:
        print("Pending-approval mutations (medium/high risk):")
        for name, n in pending_counter.most_common():
            print(f"  - {name:<28}  {n}")
        print()

    if failed_counter:
        print("Failed / other:")
        for name, n in failed_counter.most_common():
            print(f"  - {name:<28}  {n}")
        print()

    if args.csv:
        csv_path = Path(args.csv)
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        with csv_path.open("w", newline="", encoding="utf-8") as fp:
            writer = csv.DictWriter(fp, fieldnames=list(rows[0].keys()) if rows else [])
            writer.writeheader()
            for r in rows:
                writer.writerow(r)
        print(f"wrote per-workflow CSV report: {csv_path}")

    return 0 if chain_ok else 1


if __name__ == "__main__":
    sys.exit(main())
