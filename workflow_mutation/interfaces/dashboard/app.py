"""Streamlit dashboard — bulk mutation results + side-by-side drill-down.

Run from the repo root, inside the venv:

    pip install ".[dashboard]"
    streamlit run workflow_mutation/interfaces/dashboard/app.py

The app:
1. Mutates EVERY workflow in data/workflows.db under the chosen policy
   (dry-run; no DB writes until you click "Persist all")
2. Shows aggregate before/after metrics
3. Shows a sortable table of all workflows with their deltas
4. Lets you pick any row to see BEFORE / AFTER side-by-side
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import streamlit as st

from workflow_mutation import autodiscover, build_for_runtime
from workflow_mutation.application.commands.mutate_workflow_command import (
    MutateWorkflowCommand,
)
from workflow_mutation.application.commands.plan_mutations_command import (
    PlanMutationsCommand,
)
from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.registry import get as get_mutation

# -------------------------------------------------------------------- setup
st.set_page_config(
    page_title="workflow_mutation — Bulk Before vs After",
    layout="wide",
    initial_sidebar_state="expanded",
)
autodiscover()


@st.cache_resource
def _build_app(workflows_db: str, mutations_db: str):  # type: ignore[no-untyped-def]
    return build_for_runtime(
        matebackend_workflows_db_path=workflows_db,
        mutations_db_path=mutations_db,
    )


st.sidebar.header("workflow_mutation")
default_wf_db = os.environ.get("MATEBACKEND_WORKFLOWS_DB", "data/workflows.db")
default_mu_db = os.environ.get("MUTATIONS_DB_PATH", "data/mutations.db")
workflows_db = st.sidebar.text_input("workflows.db", value=default_wf_db)
mutations_db = st.sidebar.text_input("mutations.db", value=default_mu_db)

if not Path(workflows_db).exists():
    st.sidebar.error(f"not found: {workflows_db}")
    st.stop()

policy = st.sidebar.selectbox(
    "Policy",
    ["safe_only", "standard", "aggressive", "audit_only"],
    index=1,
)
limit = st.sidebar.number_input(
    "Limit (0 = all)", min_value=0, value=0, step=10
)

app = _build_app(workflows_db, mutations_db)


# -------------------------------------------------------- core bulk mutator
def _apply_plan_in_memory(wf_before: Workflow, plan_items, policy: str):  # type: ignore[no-untyped-def]
    """Replay the planned mutations on a fresh copy. No DB writes."""
    wf_after = wf_before
    applied: list[dict] = []
    pending: list[dict] = []
    failed: list[dict] = []
    for planned in plan_items:
        cls = get_mutation(planned.mutation_name)
        risk = getattr(cls, "risk", "high")
        needs_approval = (
            policy in {"standard", "aggressive"} and risk in {"medium", "high"}
        ) or (policy == "safe_only" and risk != "safe")
        if needs_approval:
            pending.append({
                "mutation": planned.mutation_name,
                "rationale": planned.rationale,
            })
            continue
        instance = cls()
        matches = instance.detect(wf_after)
        target = next(
            (m for m in matches if m.site == planned.match_site), matches[0] if matches else None
        )
        if target is None:
            continue
        res = instance.apply(wf_after, target)
        v = app.verifier.verify(wf_after, res.after)
        if v.passed:
            applied.append({
                "mutation": planned.mutation_name,
                "rationale": res.rationale,
                "steps_before": len(wf_after.steps),
                "steps_after": len(res.after.steps),
            })
            wf_after = res.after
        else:
            failed.append({
                "mutation": planned.mutation_name,
                "reason": "; ".join(v.failure_reasons),
            })
    return wf_after, applied, pending, failed


@st.cache_data(ttl=300, show_spinner="Mutating every workflow…")
def _bulk_results(
    workflows_db: str, mutations_db: str, policy: str, limit: int
) -> tuple[pd.DataFrame, dict]:
    """Mutate every workflow in-memory under `policy`. Returns (df, totals)."""
    app = _build_app(workflows_db, mutations_db)
    ids = app.workflow_repo.list_ids(limit=limit if limit > 0 else None)

    rows: list[dict] = []
    applied_counter: dict[str, int] = {}
    pending_counter: dict[str, int] = {}
    total_before = 0
    total_after = 0

    for wid in ids:
        wf_before = app.workflow_repo.get(wid)
        plan = app.plan_mutations.execute(
            PlanMutationsCommand(workflow_id=wid, policy_name=policy)
        )
        wf_after, applied, pending, failed = _apply_plan_in_memory(
            wf_before, plan.items, policy
        )
        steps_before = len(wf_before.steps)
        steps_after = len(wf_after.steps)
        total_before += steps_before
        total_after += steps_after
        for a in applied:
            applied_counter[a["mutation"]] = applied_counter.get(a["mutation"], 0) + 1
        for p in pending:
            pending_counter[p["mutation"]] = pending_counter.get(p["mutation"], 0) + 1
        rows.append({
            "workflow_id": wid,
            "name": wf_before.name,
            "source_user": wf_before.source_user,
            "steps_before": steps_before,
            "steps_after": steps_after,
            "delta": steps_before - steps_after,
            "applied": ", ".join(a["mutation"] for a in applied) or "—",
            "pending": ", ".join(p["mutation"] for p in pending) or "—",
            "n_applied": len(applied),
            "n_pending": len(pending),
        })

    df = pd.DataFrame(rows)
    totals = {
        "n_workflows": len(ids),
        "n_applied_workflows": int((df["n_applied"] > 0).sum()),
        "n_pending_workflows": int((df["n_pending"] > 0).sum()),
        "steps_before": total_before,
        "steps_after": total_after,
        "step_reduction": total_before - total_after,
        "step_reduction_pct": (
            (total_before - total_after) / total_before * 100 if total_before else 0.0
        ),
        "applied_counter": applied_counter,
        "pending_counter": pending_counter,
    }
    return df, totals


df, totals = _bulk_results(workflows_db, mutations_db, policy, int(limit))

# -------------------------------------------------------------- top metrics
st.title("Bulk mutation: BEFORE vs AFTER")
st.caption(
    f"All {totals['n_workflows']} workflows mutated in-memory under policy "
    f"**{policy}** (deterministic, no LLM, no DB writes until you click below)."
)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Workflows", totals["n_workflows"])
c2.metric("Steps BEFORE", totals["steps_before"])
c3.metric(
    "Steps AFTER",
    totals["steps_after"],
    delta=totals["steps_after"] - totals["steps_before"],
    delta_color="inverse",
)
c4.metric("Reduction", f"{totals['step_reduction']} ({totals['step_reduction_pct']:.1f}%)")
c5.metric("Auto-applied workflows", totals["n_applied_workflows"])

# Mutation histograms
hist_l, hist_r = st.columns(2)
with hist_l:
    st.subheader("Auto-applied (safe / low risk)")
    if totals["applied_counter"]:
        st.dataframe(
            pd.DataFrame(
                sorted(totals["applied_counter"].items(), key=lambda kv: -kv[1]),
                columns=["mutation", "count"],
            ),
            width='stretch',
            hide_index=True,
        )
    else:
        st.info("nothing auto-applied under this policy")
with hist_r:
    st.subheader("Pending approval (medium / high risk)")
    if totals["pending_counter"]:
        st.dataframe(
            pd.DataFrame(
                sorted(totals["pending_counter"].items(), key=lambda kv: -kv[1]),
                columns=["mutation", "count"],
            ),
            width='stretch',
            hide_index=True,
        )
    else:
        st.info("nothing pending under this policy")

st.divider()

# ------------------------------------------------------- workflow table + filter
st.subheader("Per-workflow results")
search = st.text_input("Filter (matches name or workflow_id)", value="")
filtered = df
if search:
    s = search.lower()
    filtered = df[
        df["name"].str.lower().str.contains(s, na=False)
        | df["workflow_id"].str.lower().str.contains(s, na=False)
    ]

show_only_changed = st.checkbox(
    "Only workflows with deltas",
    value=True,
    help="By default, only show the workflows whose AFTER differs from BEFORE. "
    "Uncheck to see all workflows (including those waiting on human approval).",
)
if show_only_changed:
    filtered = filtered[filtered["delta"] > 0]

st.caption(f"showing {len(filtered)} / {len(df)} workflows")
st.dataframe(
    filtered.sort_values("delta", ascending=False),
    width='stretch',
    hide_index=True,
    column_config={
        "workflow_id": st.column_config.TextColumn(width="small"),
        "name": st.column_config.TextColumn(width="medium"),
        "delta": st.column_config.NumberColumn(format="%d ↓"),
    },
)

st.divider()

# ---------------------------------------------------- drill-down side-by-side
st.subheader("Inspect one workflow")
if filtered.empty:
    st.info("No workflow rows to pick.")
    st.stop()

# Pick from currently-filtered set
choices = [
    f"{r.name[:60]:<60}  •  {r.source_user:<10}  •  Δ{r.delta:>3}  •  {r.workflow_id[:8]}"
    for r in filtered.itertuples()
]
choice_to_id = {c: r.workflow_id for c, r in zip(choices, filtered.itertuples())}
selected = st.selectbox("Pick a workflow", choices)
wid = choice_to_id[selected]

preview_pending = st.checkbox(
    "Preview pending-approval mutations too (visual only — no DB write)",
    value=False,
    help="Medium/high-risk mutations are queued for human approval, so by default "
    "they do NOT alter AFTER. Tick this to apply them in-memory so you can SEE the "
    "diff a human approval would produce.",
)

wf_before = app.workflow_repo.get(wid)
plan = app.plan_mutations.execute(
    PlanMutationsCommand(workflow_id=wid, policy_name=policy)
)
# If preview-pending is on, mutate as if we had aggressive auto-apply for visualization.
effective_policy = "aggressive" if preview_pending else policy
wf_after, applied, pending, failed = _apply_plan_in_memory(
    wf_before, plan.items, effective_policy
)

st.markdown(f"### {wf_before.name}")
st.caption(f"`{wid}` • {wf_before.source_user}")

# Compute the visible diff sets BEFORE we render the side-by-side.
removed = {s.id for s in wf_before.steps} - {s.id for s in wf_after.steps}
added = {s.id for s in wf_after.steps} - {s.id for s in wf_before.steps}

if not removed and not added and len(wf_before.steps) == len(wf_after.steps):
    if pending:
        st.warning(
            f"⚠️ **No visible diff under policy `{policy}`** — this workflow has "
            f"{len(pending)} mutation(s) waiting on human approval. Tick "
            f"**Preview pending-approval mutations** above to see what they'd do, "
            f"or switch policy to `aggressive` in the sidebar."
        )
    else:
        st.info(
            "No mutations apply to this workflow under the chosen policy. "
            "BEFORE and AFTER are identical by design."
        )

# Side-by-side
left, right = st.columns(2)


def _render(col, wf: Workflow, highlight: set[str], title: str, highlight_kind: str) -> None:  # type: ignore[no-untyped-def]
    col.markdown(f"**{title}  ({len(wf.steps)} steps)**")
    if not wf.steps:
        col.info("no steps")
        return
    for i, s in enumerate(wf.steps):
        hl = s.id in highlight
        prefix = (
            "🔴 " if (hl and highlight_kind == "removed") else
            ("🟢 " if (hl and highlight_kind == "added") else "   ")
        )
        with col.container(border=True):
            col.markdown(f"{prefix}**{i + 1}. `{s.action_type}`** &nbsp;·&nbsp; `{s.id}`")
            bits: list[str] = []
            if s.target:
                bits.append(f"`{s.target[:70]}`")
            if s.app_family and s.app_family != "unknown":
                bits.append(f"app=`{s.app_family}`")
            if s.duration_observed_ms:
                bits.append(f"{s.duration_observed_ms} ms")
            if bits:
                col.caption(" • ".join(bits))
            if s.rationale:
                col.caption(f"_{(s.rationale or '')[:120]}_")


_render(left, wf_before, removed, "BEFORE", "removed")
_render(right, wf_after, added, "AFTER", "added")

# Mutation log
st.markdown("#### Mutations on this workflow")
if applied:
    st.success(f"{len(applied)} applied automatically")
    for a in applied:
        st.markdown(
            f"- **{a['mutation']}** &nbsp;•&nbsp; {a['steps_before']} → "
            f"{a['steps_after']} steps &nbsp;•&nbsp; _{a['rationale']}_"
        )
if pending:
    st.warning(f"{len(pending)} pending approval")
    for p in pending:
        st.markdown(f"- **{p['mutation']}** &nbsp;•&nbsp; _{p['rationale']}_")
if failed:
    st.error(f"{len(failed)} failed verification")
    for f in failed:
        st.markdown(f"- **{f['mutation']}** &nbsp;•&nbsp; {f['reason']}")

# Provenance
with st.expander("Hash-chained provenance for this workflow"):
    rows = app.provenance_repo.list_for_workflow(wid)
    if not rows:
        st.caption("none yet — click 'Persist this run' below to write provenance")
    else:
        st.dataframe(
            pd.DataFrame([{
                "id": r.id,
                "mutation": r.mutation_name,
                "status": r.status,
                "tier1": r.tier1_passed,
                "tier2": r.tier2_passed,
                "applied_at": r.applied_at,
                "prev_hash": r.prev_hash[:10] + "…",
                "current_hash": r.row_hash[:10] + "…",
            } for r in rows]),
            width='stretch',
            hide_index=True,
        )

st.divider()
b1, b2 = st.columns(2)
if b1.button("Persist this run → write provenance", type="primary"):
    real = app.mutate_workflow.execute(
        MutateWorkflowCommand(workflow_id=wid, policy_name=policy, dry_run=False)
    )
    st.success(
        f"Run `{real.mutation_run_id}` persisted "
        f"({len(real.provenance_ids)} provenance rows)."
    )
    st.cache_data.clear()

if b2.button("Persist ALL workflows → write provenance"):
    n_runs = 0
    n_rows = 0
    for wid2 in df["workflow_id"]:
        r = app.mutate_workflow.execute(
            MutateWorkflowCommand(workflow_id=wid2, policy_name=policy, dry_run=False)
        )
        n_runs += 1
        n_rows += len(r.provenance_ids)
    ok, bad = app.provenance_repo.verify_chain()
    st.success(
        f"Persisted {n_runs} runs → {n_rows} provenance rows. "
        f"Hash chain: {'OK' if ok else f'BROKEN at {bad}'}"
    )
    st.cache_data.clear()
