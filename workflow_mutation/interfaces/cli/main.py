"""CLI main entry point — `python -m workflow_mutation ...`.

Subcommands wire into application-layer use cases. Each subcommand is a thin
adapter: parse args → build app → execute use case → present output.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import click

from workflow_mutation.application.commands.ingest_outcome_command import (
    IngestOutcomeCommand,
)
from workflow_mutation.application.commands.mutate_workflow_command import (
    MutateWorkflowCommand,
)
from workflow_mutation.application.commands.plan_mutations_command import (
    PlanMutationsCommand,
)
from workflow_mutation.application.commands.rollback_command import RollbackCommand
from workflow_mutation.application.queries.analyze_cross_staff_query import (
    AnalyzeCrossStaffQuery,
)
from workflow_mutation.application.queries.get_lineage_query import GetLineageQuery
from workflow_mutation.application.queries.get_provenance_query import (
    GetProvenanceQuery,
)
from workflow_mutation.application.queries.mine_templates_query import (
    MineTemplatesQuery,
)
from workflow_mutation.application.use_cases.analyze_cross_staff import (
    AnalyzeCrossStaff,
)
from workflow_mutation.application.use_cases.export_audit import ExportAudit
from workflow_mutation.application.use_cases.get_lineage import GetLineage
from workflow_mutation.application.use_cases.get_provenance import GetProvenance
from workflow_mutation.application.use_cases.ingest_outcome import IngestOutcome
from workflow_mutation.application.use_cases.mine_templates import MineTemplates
from workflow_mutation.application.use_cases.rollback import Rollback
from workflow_mutation.composition_root import build_for_runtime
from workflow_mutation.facade import mutate_all
from workflow_mutation.infrastructure.persistence.sqlite.cluster_repository import (
    SqliteClusterRepository,
)
from workflow_mutation.infrastructure.persistence.sqlite.weights_repository import (
    SqliteWeightsRepository,
)
from workflow_mutation.interfaces.cli.presenters import (
    apply_report_presenter,
    lineage_presenter,
    plan_presenter,
)
from workflow_mutation.visualization.renderer import to_dot, to_mermaid, to_text

_DEFAULT_MATEBACKEND_DB = "../matebackend/workflows.db"
_DEFAULT_MUTATIONS_DB = "./mutations.db"


def _resolve_paths() -> tuple[Path, Path]:
    matebackend_db = Path(
        os.environ.get("MATEBACKEND_WORKFLOWS_DB", _DEFAULT_MATEBACKEND_DB)
    )
    mutations_db = Path(os.environ.get("MUTATIONS_DB_PATH", _DEFAULT_MUTATIONS_DB))
    return matebackend_db.resolve(), mutations_db.resolve()


@click.group(help="workflow_mutation — deterministic workflow mutation SDK")
def main() -> None:
    """Entry point."""


@main.command(name="mutate", help="Mutate one workflow under a policy.")
@click.argument("workflow_id")
@click.option("--policy", "policy_name", default="safe_only", show_default=True)
@click.option("--dry-run", is_flag=True, help="Plan + apply in-memory; don't persist.")
@click.option("--summary", is_flag=True, help="Print human-readable summary instead of JSON.")
def cmd_mutate(workflow_id: str, policy_name: str, dry_run: bool, summary: bool) -> None:
    mb, mu = _resolve_paths()
    app = build_for_runtime(matebackend_workflows_db_path=mb, mutations_db_path=mu)
    result = app.mutate_workflow.execute(
        MutateWorkflowCommand(
            workflow_id=workflow_id, policy_name=policy_name, dry_run=dry_run
        )
    )
    click.echo(
        apply_report_presenter.present_summary(result)
        if summary
        else apply_report_presenter.present_result(result)
    )


@main.command(name="plan", help="Build a mutation plan for a workflow (dry-run).")
@click.argument("workflow_id")
@click.option("--policy", "policy_name", default="safe_only", show_default=True)
def cmd_plan(workflow_id: str, policy_name: str) -> None:
    mb, mu = _resolve_paths()
    app = build_for_runtime(matebackend_workflows_db_path=mb, mutations_db_path=mu)
    plan_dto = app.plan_mutations.execute(
        PlanMutationsCommand(workflow_id=workflow_id, policy_name=policy_name)
    )
    click.echo(plan_presenter.present(plan_dto))


@main.command(name="verify-chain", help="Verify provenance hash-chain integrity.")
def cmd_verify_chain() -> None:
    _, mu = _resolve_paths()
    app = build_for_runtime(
        matebackend_workflows_db_path="/dev/null", mutations_db_path=mu
    )
    ok, bad = app.provenance_repo.verify_chain()
    if ok:
        click.echo("provenance chain integrity: OK")
        sys.exit(0)
    click.echo(f"provenance chain BROKEN at row ids: {bad}", err=True)
    sys.exit(1)


@main.command(name="list-pending", help="List pending approval entries.")
def cmd_list_pending() -> None:
    _, mu = _resolve_paths()
    import sqlite3

    conn = sqlite3.connect(str(mu), timeout=60)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT id, workflow_id, mutation_name, applied_at FROM workflow_mutations "
            "WHERE status='pending_approval' ORDER BY applied_at DESC"
        ).fetchall()
    finally:
        conn.close()
    if not rows:
        click.echo("no pending approvals")
        return
    for r in rows:
        click.echo(
            f"#{r['id']:>5}  {r['workflow_id']:>20}  "
            f"{r['mutation_name']:>30}  {r['applied_at']}"
        )


@main.command(name="rollback", help="Roll back a provenance entry.")
@click.argument("provenance_entry_id", type=int)
@click.option("--reason", default="manual rollback")
def cmd_rollback(provenance_entry_id: int, reason: str) -> None:
    _, mu = _resolve_paths()
    app = build_for_runtime(
        matebackend_workflows_db_path="/dev/null", mutations_db_path=mu
    )
    use_case = Rollback(
        provenance_repo=app.provenance_repo, clock=app.clock, id_gen=app.id_gen
    )
    result = use_case.execute(
        RollbackCommand(provenance_entry_id=provenance_entry_id, reason=reason)
    )
    click.echo(
        f"rolled back #{result.target_provenance_id}; "
        f"new entry #{result.new_provenance_id}"
    )


@main.command(name="lineage", help="Show mutation lineage for a workflow.")
@click.argument("workflow_id")
def cmd_lineage(workflow_id: str) -> None:
    _, mu = _resolve_paths()
    app = build_for_runtime(
        matebackend_workflows_db_path="/dev/null", mutations_db_path=mu
    )
    use_case = GetLineage(provenance_repo=app.provenance_repo)
    lineage = use_case.execute(GetLineageQuery(workflow_id=workflow_id))
    click.echo(lineage_presenter.present(lineage))


@main.command(name="get-provenance", help="Print provenance entries for a workflow.")
@click.argument("workflow_id")
@click.option("--limit", type=int, default=100)
def cmd_get_provenance(workflow_id: str, limit: int) -> None:
    _, mu = _resolve_paths()
    app = build_for_runtime(
        matebackend_workflows_db_path="/dev/null", mutations_db_path=mu
    )
    use_case = GetProvenance(provenance_repo=app.provenance_repo)
    rows = use_case.execute(GetProvenanceQuery(workflow_id=workflow_id, limit=limit))
    click.echo(json.dumps([r.model_dump() for r in rows], indent=2, sort_keys=True))


@main.command(name="export-audit", help="Export the audit trail (CSV / JSON).")
@click.argument("workflow_id")
@click.option("--format", "fmt", type=click.Choice(["csv", "json"]), default="csv")
@click.option("--output", "out", default="-", help="Output file path or '-' for stdout.")
def cmd_export_audit(workflow_id: str, fmt: str, out: str) -> None:
    _, mu = _resolve_paths()
    app = build_for_runtime(
        matebackend_workflows_db_path="/dev/null", mutations_db_path=mu
    )
    use_case = ExportAudit(provenance_repo=app.provenance_repo)
    export = use_case.execute(workflow_id=workflow_id, format=fmt)
    if out == "-":
        click.echo(export.payload.decode("utf-8"))
    else:
        Path(out).write_bytes(export.payload)
        click.echo(f"wrote {len(export.payload)} bytes to {out}")


@main.command(name="visualize", help="Render a workflow as DOT / Mermaid / text.")
@click.argument("workflow_id")
@click.option(
    "--format", "fmt", type=click.Choice(["dot", "mermaid", "text"]), default="text"
)
def cmd_visualize(workflow_id: str, fmt: str) -> None:
    mb, mu = _resolve_paths()
    app = build_for_runtime(matebackend_workflows_db_path=mb, mutations_db_path=mu)
    wf = app.workflow_repo.get(workflow_id)
    if fmt == "dot":
        click.echo(to_dot(wf))
    elif fmt == "mermaid":
        click.echo(to_mermaid(wf))
    else:
        click.echo(to_text(wf))


@main.command(
    name="ingest-outcome", help="Fold an outcome signal into Bayesian weights."
)
@click.argument("mutation_run_id")
@click.argument("mutation_names", nargs=-1, required=True)
@click.option("--success/--failure", default=True)
def cmd_ingest_outcome(
    mutation_run_id: str, mutation_names: tuple[str, ...], success: bool
) -> None:
    _, mu = _resolve_paths()
    weights = SqliteWeightsRepository(mu)
    use_case = IngestOutcome(weights_repo=weights)
    result = use_case.execute(
        IngestOutcomeCommand(mutation_run_id=mutation_run_id, success=success),
        applied_mutation_names=list(mutation_names),
    )
    for u in result.updates:
        click.echo(
            f"  {u.mutation_name:<28}  α={u.alpha:.2f}  β={u.beta:.2f}  "
            f"mean={u.mean:.3f}  n={u.n_samples}"
        )


@main.command(name="analyze-cross-staff", help="Surface cross-staff clusters for a role.")
@click.argument("role")
@click.option("--min-size", "min_size", type=int, default=3, show_default=True)
def cmd_analyze_cross_staff(role: str, min_size: int) -> None:
    _, mu = _resolve_paths()
    repo = SqliteClusterRepository(mu)
    use_case = AnalyzeCrossStaff(cluster_repo=repo)
    report = use_case.execute(
        AnalyzeCrossStaffQuery(role=role, min_cluster_size=min_size)
    )
    click.echo(
        json.dumps(
            {
                "role": report.role,
                "clusters": [
                    {
                        "cluster_id": c.cluster_id,
                        "members": list(c.member_workflow_ids),
                        "template_id": c.template_id,
                    }
                    for c in report.clusters
                ],
                "avg_cluster_size": report.avg_cluster_size,
            },
            indent=2,
        )
    )


@main.command(name="mine-templates", help="Mine canonical templates per role.")
@click.option("--role", default=None)
@click.option("--min-support", "min_support", type=int, default=3)
def cmd_mine_templates(role: str | None, min_support: int) -> None:
    mb, mu = _resolve_paths()
    app = build_for_runtime(matebackend_workflows_db_path=mb, mutations_db_path=mu)
    cluster_repo = SqliteClusterRepository(mu)
    use_case = MineTemplates(cluster_repo=cluster_repo, workflow_repo=app.workflow_repo)
    candidates = use_case.execute(
        MineTemplatesQuery(role=role, min_support=min_support)
    )
    click.echo(
        json.dumps(
            [
                {
                    "template_id": c.template_id,
                    "role": c.role,
                    "cluster_id": c.cluster_id,
                    "n_members": c.n_members,
                    "support": c.support,
                }
                for c in candidates
            ],
            indent=2,
        )
    )


@main.command(
    name="run-all",
    help="One-call: mutate every workflow + write report. The headline command.",
)
@click.option("--policy", "policy_name", default="standard", show_default=True)
@click.option("--reset", is_flag=True, help="Delete mutations.db first for a fresh chain.")
@click.option("--dry-run", is_flag=True, help="No DB writes; just compute the report.")
@click.option("--limit", type=int, default=None, help="Only first N workflows.")
@click.option("--csv", "csv_path", default=None, help="Optional per-workflow CSV output path.")
def cmd_run_all(
    policy_name: str,
    reset: bool,
    dry_run: bool,
    limit: int | None,
    csv_path: str | None,
) -> None:
    """One-call mutate-everything: prints summary, optionally writes CSV."""
    mb, mu = _resolve_paths()
    report = mutate_all(
        workflows_db=mb,
        mutations_db=mu,
        policy=policy_name,
        limit=limit,
        dry_run=dry_run,
        reset=reset,
    )
    click.echo(report.summary())
    if csv_path:
        report.to_csv(csv_path)
        click.echo(f"wrote per-workflow CSV: {csv_path}")


if __name__ == "__main__":
    main()
