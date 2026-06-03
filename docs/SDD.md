# Software Definition Document — v6.0
## `workflow_mutation` — Hexagonal + DDD Python SDK

| Field | Value |
|---|---|
| Version | 6.0 (Hexagonal + DDD building blocks) |
| Status | Final draft for repo bootstrap |
| Author | Misganaw — ChipChip |
| Date | 2026-06-03 |
| Supersedes | v5.0, v4.0, v3.2, v3.1, v3.0, v2.0, v1.0 |
| Design center | **Zero LLM. Deterministic. Hexagonal (Ports & Adapters) + Domain-Driven Design.** |
| Repo | `workflow_mutation/` (sibling of `matebackend/` in workspace) |

---

## 0. Executive Summary

`workflow_mutation` is a deterministic Python SDK that converts noisy extracted workflows into clean, automatable workflow specifications. It uses zero LLM calls, runs fully offline, and produces output that the existing agent builder (Gate 3) consumes through existing schema fields.

### The problem (measured)
Gate 2 (WI classification) of the current ChipChip benchmark shows:
- **3% of (workflow × model) cells produce `yes` with ROI**
- **97% produce `no` or `partial`** — models refuse to commit because the input is too noisy
- ROI values for the few `yes` cells vary across models by **up to 100×** for the same workflow (model A says $72/yr, model C says $7,000/yr for the same row)

This is not a model-quality problem. It is an **input-quality problem**: the workflows fed into Gate 2 are raw observations — full of interruptions, idle gaps, dead-end clicks, and no inferred triggers. The model is being asked to evaluate a mess and is correctly refusing.

### What `workflow_mutation` does
1. **Reads** the noisy extracted workflow from production `workflows.db` (read-only)
2. **Applies** named deterministic transformations (mutations) to produce a clean version
3. **Verifies** preservation of outputs, effects, and causal chains
4. **Writes** the cleaned workflow into the same production schema fields Gate 3 already reads
5. **Records** every change with hash-chained, append-only provenance

The agent builder downstream is unchanged. It just receives cleaner input.

### Six core guarantees
1. **Zero LLM calls** — anywhere, ever, in any code path
2. **Zero outbound network calls** — fully offline-capable
3. **Deterministic by definition** — same input → same output, every time
4. **Cross-staff statistical leverage** — every additional employee makes detection sharper
5. **Hash-chained provenance** — tamper-evident audit trail for SOC2
6. **Empirical calibration** — confidence scores tuned by isotonic regression on real outcomes

### Why this matters
| Metric | Today (no mutation) | Target (after mutation) |
|---|---|---|
| Gate 2 `yes`-with-ROI rate | 3% | ≥40% |
| ROI variance across models (same workflow) | up to 100× | 1× (deterministic) |
| Agent build downstream input quality | "model invents structure" | "model receives clean spec" |
| LLM monthly cost (mutation layer) | n/a | **$0** |

---

## 1. Problem Statement (anchored in ChipChip data)

### 1.1 What the benchmark CSV tells us

Of 98 workflows × 16 models = 1,568 evaluated cells:

| Category | Cell count | % |
|---|---|---|
| `no` (not automatable) | ~1,333 | 85% |
| `partial` (hedged) | ~188 | 12% |
| `yes` with ROI ($X/yr) | ~47 | 3% |

Only 5 workflows attracted ≥4 yes-votes out of 21 models. Everything else: 0–3.

### 1.2 Why models say `no`

Six causes, stacked:
1. **Noise hides the automatable core** — 47 noisy steps look unautomatable; the underlying 4-step workflow is trivially automatable
2. **No inferred trigger** — without "runs daily M-F at 09:00" the model cannot compute ROI
3. **No tool registry context** — model doesn't know QuickBooks/Telegram APIs exist; assumes UI is required
4. **Vague extracted goal** — upstream summarization sometimes obscures structure
5. **Conservative prompt** — framework rewards "no" under doubt
6. **Cross-employee patterns invisible** — same Finance Ops do the same workflow; model only sees one instance

### 1.3 What mutation solves

| Cause | Mutation that fixes it |
|---|---|
| Noise hides the core | `remove_interruption`, `remove_idle_gap`, `remove_dead_end_click`, `merge_repeated_loop` |
| No inferred trigger | `infer_trigger` — observed cadence → cron expression |
| No tool registry context | `swap_ui_to_api` + ChipChip tool registry (Section 40) |
| Vague extracted goal | `align_to_peer_template` — borrow structure from cluster centroid |
| Conservative prompt | n/a (Gate 2 prompt is upstream; mutation doesn't touch it but the cleaned input now reads as confidently automatable) |
| Cross-employee patterns invisible | `propagate_peer_trigger`, `borrow_peer_optimization`, cross-staff template induction |

### 1.4 Measurable target

After deploying mutation in front of Gate 2, against the same 98 workflows:
- `yes`-with-ROI rate: 3% → ≥40%
- ROI standard deviation across models (same workflow): >$2000 → <$50
- "Pending human approval" queue: 0 → ~20% of workflows (medium-risk mutations needing signoff)

---

## 2. Real-World Anchor — 7 Workflows from the Pivot CSV

Each example shows the actual workflow from the benchmark and the expected mutation outcome.

### 2.1 Workflow #11 — *Daily Transaction Reconciliation* (Betemariam Nigatu, Finance)

**Today**: 0/16 yes votes, no ROI computed.
- Why models said no: 47 raw steps including 4 Slack interruptions, 2 idle gaps, manual paste loop ×24 into QuickBooks
- No `trigger` inferred → models cannot multiply for ROI

**After mutation**:
- `remove_interruption` × 4 → 4 Slack tangents dropped
- `remove_idle_gap` × 2 → idle periods collapsed
- `merge_repeated_loop` × 1 → 24 paste actions → 1 batch operation
- `infer_trigger` → "runs Mon-Fri 09:00 ±1.4min" from 25 observed instances over 5 weeks
- `swap_ui_to_api` → QuickBooks UI → `POST /v3/company/{id}/invoice` (high risk, requires approval)

**Expected Gate 2 verdict**: `yes` with ROI ~$1,000/yr (8 min × 250 runs × $30/hr).

### 2.2 Workflow #36 — *SGL Migration Content Planning Sheet Update* (Dagim Getachew)

**Today**: 5/21 yes votes, ROI varies from $92/yr to $461/yr across models — same workflow.

**After mutation**:
- `infer_trigger` → "weekly Monday" pattern detected
- `parameterize_for_reuse` → recurring sheet ID + tab name extracted
- `merge_repeated_loop` → 12 row-updates → batch update

**Expected Gate 2 verdict**: `yes` with ROI ~$375/yr — same across **all** models (deterministic post-processor).

### 2.3 Workflow #58 — *YouTube video browsing and playback* (Eman Yimer)

**Today**: split across `no`/`partial` with 2 yes votes.

**After mutation**:
- `flag_anomaly` — this workflow has low peer consensus (Eman is in customer-support cluster; cluster peers don't browse YouTube)
- Surfaces in anomaly inbox for HR review
- Does NOT auto-flip to "yes"

**Expected outcome**: appears in the analyst inbox, correctly stays unautomated (this is genuinely non-work activity).

### 2.4 Workflow #4 — *API Request Routing and Testing* (Mehari Fitihamlak, Engineering)

**Today**: 0 yes votes, lots of `partial` hedging.

**After mutation**:
- `extract_reusable_template` — observed across multiple test runs → API test template
- `parameterize_for_reuse` — endpoint, method, payload promoted to parameters
- `infer_trigger` — ad-hoc (no cadence) → manual trigger, 24 runs/yr default

**Expected Gate 2 verdict**: `yes` with ROI ~$400/yr — small but real.

### 2.5 Workflow #1 — *Flash Sale Campaign Multi-Channel Broadcast* (Dagim Getachew)

**Today**: 5/21 yes votes; ROIs vary $24 to $255.

**After mutation**:
- `merge_repeated_loop` — broadcast to N channels collapses to one batch op
- `infer_trigger` — observed cadence (~3 campaigns/month from `workflow_occurrence_dates`)
- `propagate_peer_trigger` — Dagim's peers in Marketing have same cadence; consensus signal

**Expected Gate 2 verdict**: `yes` with ROI ~$540/yr (15 min × 36 runs/yr × $30/hr) — consistent across models.

### 2.6 Workflow #87 — *Fix and submit WHT March 2026 in eTax* (Yasmin Behailu, Finance)

**Today**: 0 yes votes — partial across the board.

**After mutation**:
- `infer_trigger` — monthly cadence (12 runs/yr) from observed dates
- `extract_reusable_template` — eTax submission template (parameter: month/year)
- `insert_guard` — destructive submit action gets pre-validation step

**Expected Gate 2 verdict**: `yes` with ROI ~$180/yr (30 min × 12 runs × $30/hr).

### 2.7 Workflow #98 — *Consult AI Assistant* (Dagim Getachew)

**Today**: 21/21 votes for `no` — the only true "NO consensus" in the entire pivot.

**After mutation**:
- No mutation applies (no repetition, no clear structure, no measurable outputs)
- Stays `no`

**Expected outcome**: unchanged. **The mutation SDK correctly refuses to alter workflows that genuinely don't fit automation patterns.** This is the boundary case showing the SDK is honest.

---

## 3. Purpose & Design Center

`workflow_mutation` is the missing semantic transformation layer between extraction (Gate 1a/1b/2) and agent build (Gate 3). It takes observation and produces specification.

### Design center
- **Zero LLM**, anywhere, ever
- **Deterministic** — every output reproducible from inputs
- **Single-purpose mutations** — small, named, testable
- **Statistical leverage** — cross-instance + cross-employee
- **Audit-grade** — hash-chained provenance
- **Production-hardened** — SLAs, runbooks, observability, multi-tenant
- **ChipChip-anchored** — real tool registry, real workflow types, real metrics

### What the SDK is NOT
- Not a re-extractor (workflow_extraction handles that)
- Not an agent builder (Gate 3 handles that)
- Not an LLM rewriter
- Not a real-time / streaming system
- Not a free-form classifier

---

## 4. Goals & Non-Goals

### Goals
| ID | Goal |
|---|---|
| G-01 | Convert observed workflows to automatable specs **without any LLM call** |
| G-02 | Move Gate 2 `yes`-with-ROI rate from 3% to ≥40% on the existing 98-workflow corpus |
| G-03 | Reduce cross-model ROI variance from up to 100× to ≤2× for the same workflow |
| G-04 | Hash-chain provenance for SOC2-grade audit |
| G-05 | Cross-staff analysis as a first-class layer |
| G-06 | New mutations require no prompt engineering — just primitives + taxonomies |
| G-07 | Median single-workflow mutation < 100ms; p99 < 1s |
| G-08 | Fully offline-capable; no required outbound network |
| G-09 | The system improves with every workflow processed (Bayesian + calibration + evolution) |
| G-10 | Onboarded engineer ships first mutation in week 1 |
| G-11 | Compliance posture: no third-party data processors |
| G-12 | Cross-tenant template sharing safe under differential privacy |

### Non-Goals
- LLM calls anywhere
- LLM verification, judge, panel, narrator
- Real-time / streaming mutation
- Self-modifying mutation code
- Synthesizers that invent steps from semantic understanding
- Replacing Gate 1a / 1b / 2 / 3

---

## 5. Stakeholders & Users

| Stakeholder | Primary interaction |
|---|---|
| Workflow analysts | Approval queue, anomaly inbox, diff viewer |
| Backend engineers | Mutation authoring (primitives + taxonomies + DSL) |
| Agent-build team | Consumes mutated workflows via existing schema fields |
| Compliance / audit | Hash-chain provenance, replay, exports |
| Data scientists | Bayesian weights, calibration curves, A/B framework, evolutionary results |
| HR / Operations | Role-based templates, cross-staff anomaly reports |
| Plugin authors (3rd-party) | Mutation plugin SDK, publishing pipeline |
| End users (employees) | Read-only diff view |

---

## 6. Glossary

- **Workflow** — typed DAG of steps for one cohesive task
- **Step** — node, richly typed (action_type, target_kind, app_family, …)
- **Edge** — directional dependency (data / temporal / conditional)
- **IR** — immutable in-memory representation
- **Primitive** — reusable deterministic algorithm
- **Mutation** — named transformation built from primitives
- **DSL** — declarative authoring language for mutations
- **Match** — site within a workflow where a mutation could apply
- **Plan** — ordered list of (mutation, match) pairs
- **Policy** — risk threshold + blocklists + tenant config
- **Provenance** — append-only, hash-chained audit trail
- **Verifier** — two-tier deterministic gate (structural + semantic preservation)
- **Taxonomy** — YAML rule files
- **Cross-Staff Cluster** — group of workflows sharing role + structural similarity
- **Workflow Template** — canonical form induced from a cluster
- **Knowledge Graph** — heterogeneous graph linking employees, workflows, tools, time
- **Calibration Curve** — empirical raw → calibrated confidence per mutation
- **Evolutionary Chain** — mutation sequence discovered by GA with outcome-based fitness
- **Marketplace** — opt-in registry of anonymized cross-tenant templates
- **Output Spec** — declared list of outputs a workflow produces
- **Effect Set** — external side-effects of a workflow
- **Lineage** — full chain of mutations applied to a workflow over time
- **Plugin** — externally-authored mutation package
- **Counterfactual** — analysis of "what would happen if step X didn't exist"

---

## 7. Functional Requirements

| ID | Requirement |
|---|---|
| FR-01 | Load workflows from `workflows` / `pdd_*` / `cross_staff_clusters` into the IR |
| FR-02 | Detect mutation sites using deterministic primitives only |
| FR-03 | Apply mutations producing new workflow + structured diff |
| FR-04 | Verify each mutation via tier-1 (structural) + tier-2 (semantic-preserving) |
| FR-05 | Route risk ≥ medium mutations to human approval queue |
| FR-06 | Persist hash-chained provenance with numeric evidence |
| FR-07 | Support configurable policies (max risk, blocklist, allowlist, min confidence, tenant) |
| FR-08 | Reverse any applied mutation via provenance |
| FR-09 | Export the mutated workflow into existing production schema fields (Section 51) |
| FR-10 | CLI for single-workflow mutation (dry-run + apply) |
| FR-11 | Python API for batch / programmatic use |
| FR-12 | Autodiscover mutations from `library/` directory |
| FR-13 | Accept outcome signals; update Bayesian Beta posteriors per (mutation × context) |
| FR-14 | Maintain empirical calibration curves per mutation |
| FR-15 | Auto-blocklist mutations whose calibrated success rate drops below threshold |
| FR-16 | Run A/B experiments between two policies on the same workflow set |
| FR-17 | Mine cross-workflow templates within and across employees |
| FR-18 | Detect role-level anomalies; surface to analyst inbox |
| FR-19 | Run evolutionary mutation search using outcome-based fitness |
| FR-20 | Maintain a queryable Workflow Knowledge Graph |
| FR-21 | Maintain per-tenant policy isolation |
| FR-22 | Support opt-in anonymized cross-tenant template marketplace |
| FR-23 | Support mutation authoring via DSL (declarative, not just code) |
| FR-24 | Support 3rd-party mutation plugins via packaged distribution |
| FR-25 | Track workflow lineage across multiple mutation passes |
| FR-26 | Bulk-mutate N workflows in parallel with progress reporting |
| FR-27 | Render workflow IR as graphviz/SVG diagrams for review |
| FR-28 | Counterfactual primitive: "what changes if step X is removed" |
| FR-29 | Statistical significance gating on outcome-driven weight updates |
| FR-30 | Built-in performance profiler for primitives and mutations |
| FR-31 | Export compliance audit reports (CSV / JSON / PDF) |

---

## 8. Non-Functional Requirements

| ID | Requirement |
|---|---|
| NFR-01 | Mutation `apply()` is deterministic |
| NFR-02 | Mutation `detect()` uses NO LLMs |
| NFR-03 | Verifier uses NO LLMs |
| NFR-04 | **Zero outbound LLM calls in the entire SDK** |
| NFR-05 | The SDK has no required network egress |
| NFR-06 | Single-workflow mutation: p50 < 100ms, p99 < 1s |
| NFR-07 | Cross-staff cluster query: p50 < 200ms |
| NFR-08 | Knowledge graph point query: p50 < 50ms |
| NFR-09 | The SDK is read-only against `workflows` / `pdd_*` / `cross_staff_clusters` |
| NFR-10 | The IR is immutable |
| NFR-11 | Default policy is `safe_only` |
| NFR-12 | WAL mode + 5-min busy_timeout + autocommit on all writes |
| NFR-13 | Memory < 50MB per workflow even for large daily workflows |
| NFR-14 | Concurrent mutation of independent workflows is safe |
| NFR-15 | Provenance hash chain verifiable in O(N) |
| NFR-16 | Cross-tenant marketplace data passes differential privacy ε ≤ 1.0 |
| NFR-17 | Evolutionary search budget capped per generation |
| NFR-18 | Authoring a new mutation: end-to-end in < 1 day for an onboarded engineer |
| NFR-19 | Test suite runs in < 60 seconds on a 4-core dev machine |
| NFR-20 | Plugin loading is sandboxed (no arbitrary code execution; signature-verified) |
| NFR-21 | Bulk mutation: ≥500 workflows/hour on a 4-core box |

---

## 9. Repo Layout & Dev Environment

### 9.1 Architectural pattern — Hexagonal + Domain-Driven Design

The SDK follows **Hexagonal Architecture (Ports & Adapters)** with **Clean Architecture's dependency rule** AND **Domain-Driven Design tactical patterns** (entities, value objects, aggregates, domain events, specifications, factories, domain services).

```
          ┌─────────────────────────────────────────────┐
          │           interfaces/  (inbound)            │   CLI, HTTP, dashboard
          │     ↓ drives ↓                              │
          ├─────────────────────────────────────────────┤
          │           application/  (use cases)         │   MutateWorkflow, PlanMutations
          │     ↓ depends on Ports ↓                    │
          ├─────────────────────────────────────────────┤
          │           application/ports/                │   Interfaces: Repositories, Gates, Clock
          │     ↑ implemented by ↑                      │
          ├─────────────────────────────────────────────┤
          │           infrastructure/  (outbound)       │   SQLite, YAML, system clock, file I/O
          ├─────────────────────────────────────────────┤
          │           domain/  (pure core)              │   Workflow, Step, Mutation, Verifier
          │     no I/O, no clock, no env, no DB         │
          └─────────────────────────────────────────────┘
```

**Five layers, four rules:**

1. **`domain/`** — entities + business rules. No SQLite, no clock, no file I/O, no env vars. Pure Python types + invariants.
2. **`application/`** — use cases that orchestrate the domain via **ports** (Protocols). Doesn't know about SQLite or YAML; only knows port interfaces.
3. **`application/ports/`** — interface contracts that infrastructure must implement (Repository, Gate, Clock, IdGenerator, Exporter).
4. **`infrastructure/`** — concrete adapters that implement ports (`SQLiteWorkflowRepository`, `YAMLTaxonomyRepository`, `SystemClock`, …).
5. **`interfaces/`** — inbound adapters (CLI, HTTP, dashboard) that drive use cases. `composition_root.py` wires everything together; it's the only place that knows about both ports and concrete adapters.

This buys us:
- **Testability without I/O** — in-memory fakes implement the ports
- **Replaceable infrastructure** — switch SQLite → Postgres by writing a new adapter; domain and use cases unchanged
- **Domain purity** — business rules in one place, immune to framework churn
- **Easy plug-in** — third-party adapters/mutations follow the same port contracts

### 9.2 Top-level directory

```
workflow_mutation/                            ← repo root, sibling of matebackend/
├── workflow_mutation/                        ← Python package root
│   ├── __init__.py                           ← public re-exports
│   ├── registry.py                           ← Mutation registry + autodiscovery
│   ├── composition_root.py                   ← Wires ports ↔ adapters into the app facade
│   │
│   ├── domain/                               ← PURE CORE — no external deps, no I/O
│   │   ├── __init__.py
│   │   │
│   │   ├── entities/                         ← Identity + lifetime
│   │   │   ├── __init__.py
│   │   │   ├── workflow.py                   ← Workflow (aggregate root)
│   │   │   ├── mutation_run.py               ← MutationRun (lifetime: detect→apply→verify→persist)
│   │   │   ├── approval_request.py           ← ApprovalRequest (pending→granted/rejected/expired)
│   │   │   └── lineage.py                    ← Lineage tree entity
│   │   │
│   │   ├── value_objects/                    ← Immutable, no identity, equal-by-value
│   │   │   ├── __init__.py
│   │   │   ├── ids.py                        ← WorkflowId, StepId, MutationRunId, RowHash (typed IDs)
│   │   │   ├── step.py                       ← Step
│   │   │   ├── edge.py                       ← Edge (kind, from, to)
│   │   │   ├── trigger.py                    ← Trigger
│   │   │   ├── workflow_parameter.py
│   │   │   ├── output_spec.py
│   │   │   ├── effect_spec.py
│   │   │   ├── match.py                      ← Match (a mutation site)
│   │   │   ├── step_diff.py                  ← StepDiff
│   │   │   ├── mutation_result.py            ← MutationResult
│   │   │   ├── verification_result.py        ← VerificationResult
│   │   │   ├── policy.py                     ← Policy
│   │   │   ├── risk_level.py                 ← RiskLevel enum
│   │   │   ├── confidence_score.py           ← ConfidenceScore (raw + calibrated)
│   │   │   └── numeric_evidence.py           ← NumericEvidence
│   │   │
│   │   ├── aggregates/                       ← Consistency boundaries
│   │   │   ├── __init__.py
│   │   │   ├── workflow_aggregate.py         ← Workflow + Steps + Edges + OutputSpec + EffectSpec
│   │   │   └── mutation_run_aggregate.py     ← MutationRun + applied mutations + provenance refs
│   │   │
│   │   ├── events/                           ← Domain events (facts that happened)
│   │   │   ├── __init__.py
│   │   │   ├── base.py                       ← DomainEvent base + event_id, occurred_at
│   │   │   ├── workflow_loaded.py
│   │   │   ├── plan_built.py
│   │   │   ├── mutation_applied.py
│   │   │   ├── mutation_rolled_back.py
│   │   │   ├── verifier_failed.py
│   │   │   ├── approval_requested.py
│   │   │   ├── approval_granted.py
│   │   │   ├── approval_rejected.py
│   │   │   ├── approval_expired.py
│   │   │   ├── outcome_ingested.py
│   │   │   ├── weight_updated.py
│   │   │   ├── calibration_recomputed.py
│   │   │   ├── anomaly_flagged.py
│   │   │   ├── auto_blocklist_event.py
│   │   │   ├── template_promoted.py
│   │   │   └── chain_integrity_failed.py
│   │   │
│   │   ├── services/                         ← Domain operations (not part of any entity)
│   │   │   ├── __init__.py
│   │   │   ├── workflow_verifier.py          ← Tier 1 + Tier 2 rules
│   │   │   ├── plan_builder.py               ← Planning logic
│   │   │   ├── lineage_tree_builder.py
│   │   │   └── essentiality_evaluator.py     ← Counterfactual essentiality
│   │   │
│   │   ├── specifications/                   ← Encapsulated business rules
│   │   │   ├── __init__.py
│   │   │   ├── output_preserved.py
│   │   │   ├── effect_preserved.py
│   │   │   ├── causal_chain_intact.py
│   │   │   ├── duration_sane.py
│   │   │   ├── confidence_protected.py
│   │   │   ├── high_essentiality.py
│   │   │   ├── can_apply_mutation.py
│   │   │   └── requires_approval.py
│   │   │
│   │   ├── factories/                        ← Complex aggregate construction
│   │   │   ├── __init__.py
│   │   │   ├── workflow_factory.py
│   │   │   ├── mutation_run_factory.py
│   │   │   └── lineage_factory.py
│   │   │
│   │   ├── protocols/                        ← Type contracts
│   │   │   ├── __init__.py
│   │   │   └── mutation.py                   ← The Mutation Protocol every library impl follows
│   │   │
│   │   └── exceptions/                       ← Domain-specific errors
│   │       ├── __init__.py
│   │       ├── base.py                       ← DomainError base
│   │       ├── workflow_not_found.py
│   │       ├── policy_violation.py
│   │       ├── mutation_conflict.py
│   │       ├── verifier_failed.py
│   │       ├── approval_timeout.py
│   │       ├── rollback_impossible.py
│   │       └── budget_exhausted.py
│   │
│   ├── application/                          ← USE CASES — orchestrate domain via ports
│   │   ├── __init__.py
│   │   │
│   │   ├── commands/                         ← Write intents (CQRS)
│   │   │   ├── __init__.py
│   │   │   ├── mutate_workflow_command.py
│   │   │   ├── plan_mutations_command.py
│   │   │   ├── apply_plan_command.py
│   │   │   ├── rollback_command.py
│   │   │   ├── ingest_outcome_command.py
│   │   │   ├── approve_command.py
│   │   │   └── reject_command.py
│   │   │
│   │   ├── queries/                          ← Read intents (CQRS)
│   │   │   ├── __init__.py
│   │   │   ├── get_provenance_query.py
│   │   │   ├── list_pending_approvals_query.py
│   │   │   ├── verify_chain_query.py
│   │   │   ├── get_lineage_query.py
│   │   │   ├── analyze_cross_staff_query.py
│   │   │   └── mine_templates_query.py
│   │   │
│   │   ├── use_cases/                        ← Orchestrators consuming Commands/Queries
│   │   │   ├── __init__.py
│   │   │   ├── mutate_workflow.py
│   │   │   ├── plan_mutations.py
│   │   │   ├── apply_plan.py
│   │   │   ├── rollback.py
│   │   │   ├── ingest_outcome.py
│   │   │   ├── analyze_cross_staff.py
│   │   │   ├── mine_templates.py
│   │   │   ├── verify_chain.py
│   │   │   └── export_audit.py
│   │   │
│   │   ├── handlers/                         ← Domain event handlers
│   │   │   ├── __init__.py
│   │   │   ├── on_mutation_applied.py
│   │   │   ├── on_approval_granted.py
│   │   │   ├── on_outcome_ingested.py
│   │   │   ├── on_chain_integrity_failed.py
│   │   │   └── on_auto_blocklist_event.py
│   │   │
│   │   ├── dtos/                             ← Data transfer between layers
│   │   │   ├── __init__.py
│   │   │   ├── plan_dto.py
│   │   │   ├── apply_report_dto.py
│   │   │   ├── mutate_result_dto.py
│   │   │   ├── provenance_entry_dto.py
│   │   │   └── lineage_dto.py
│   │   │
│   │   ├── services/                         ← Cross-cutting application services
│   │   │   ├── __init__.py
│   │   │   ├── unit_of_work.py               ← Transaction boundary
│   │   │   ├── transaction_manager.py
│   │   │   └── error_translator.py           ← infra → domain errors
│   │   │
│   │   └── ports/                            ← Outbound interfaces (Protocols)
│   │       ├── __init__.py
│   │       ├── repositories/                 ← Data access
│   │       │   ├── workflow_repository.py
│   │       │   ├── provenance_repository.py
│   │       │   ├── weights_repository.py
│   │       │   ├── calibration_repository.py
│   │       │   ├── cluster_repository.py
│   │       │   ├── knowledge_graph_repository.py
│   │       │   └── taxonomy_repository.py
│   │       ├── gateways/                     ← External services
│   │       │   ├── approval_gateway.py
│   │       │   └── exporter_gateway.py
│   │       └── infrastructure/               ← Low-level abstractions
│   │           ├── clock.py
│   │           ├── id_generator.py
│   │           └── event_bus.py
│   │
│   ├── infrastructure/                       ← ADAPTERS — implement ports
│   │   ├── __init__.py
│   │   │
│   │   ├── persistence/
│   │   │   ├── __init__.py
│   │   │   ├── sqlite/
│   │   │   │   ├── workflow_repository.py    ← reads matebackend/workflows.db (RO)
│   │   │   │   ├── provenance_repository.py  ← writes mutations.db (hash-chained)
│   │   │   │   ├── weights_repository.py
│   │   │   │   ├── calibration_repository.py
│   │   │   │   ├── cluster_repository.py
│   │   │   │   ├── knowledge_graph_repository.py
│   │   │   │   └── unit_of_work.py
│   │   │   ├── yaml/
│   │   │   │   └── taxonomy_repository.py
│   │   │   └── memory/                       ← In-memory implementations (tests + dev)
│   │   │       ├── workflow_repository.py
│   │   │       └── provenance_repository.py
│   │   │
│   │   ├── messaging/                        ← Event bus
│   │   │   ├── __init__.py
│   │   │   ├── in_memory_event_bus.py
│   │   │   └── persistent_event_bus.py       ← SQLite outbox pattern
│   │   │
│   │   ├── gateways/                         ← External adapters
│   │   │   ├── __init__.py
│   │   │   ├── matebackend_exporter.py       ← writes back to matebackend schema
│   │   │   ├── cli_approval_gate.py
│   │   │   └── queue_approval_gate.py
│   │   │
│   │   ├── system/                           ← Clock + ID + env
│   │   │   ├── __init__.py
│   │   │   ├── clock.py
│   │   │   ├── id_generator.py
│   │   │   └── env_config.py
│   │   │
│   │   ├── observability/                    ← Cross-layer telemetry
│   │   │   ├── __init__.py
│   │   │   ├── logger.py
│   │   │   ├── metrics.py
│   │   │   └── tracer.py
│   │   │
│   │   └── security/                         ← Plugin signing / verification
│   │       ├── __init__.py
│   │       └── plugin_signature_verifier.py
│   │
│   ├── interfaces/                           ← INBOUND ADAPTERS
│   │   ├── __init__.py
│   │   ├── cli/
│   │   │   ├── main.py                       ← `python -m workflow_mutation`
│   │   │   ├── commands/                     ← One file per CLI subcommand
│   │   │   │   ├── mutate.py
│   │   │   │   ├── plan.py
│   │   │   │   ├── rollback.py
│   │   │   │   ├── verify_chain.py
│   │   │   │   ├── list_pending.py
│   │   │   │   ├── analyze_cross_staff.py
│   │   │   │   └── export_audit.py
│   │   │   └── presenters/                   ← Format use-case output for CLI
│   │   │       ├── plan_presenter.py
│   │   │       ├── apply_report_presenter.py
│   │   │       └── lineage_presenter.py
│   │   ├── http/                             ← (future)
│   │   └── dashboard/                        ← (future) Streamlit adapter
│   │
│   ├── library/                              ← Mutations (use domain + primitives)
│   │   ├── pruners/
│   │   ├── compressors/
│   │   ├── enrichers/
│   │   ├── transformers/
│   │   ├── restructurers/
│   │   └── cross_staff/
│   │
│   ├── primitives/                           ← Reusable pure algorithms
│   │   ├── graph.py
│   │   ├── sequence.py
│   │   ├── statistical.py
│   │   ├── clustering.py
│   │   ├── information.py
│   │   ├── preservation.py
│   │   ├── lookup.py
│   │   ├── kg_queries.py
│   │   ├── calibration_ops.py
│   │   └── counterfactual.py
│   │
│   ├── shared/                               ← Shared Kernel (cross-bounded-context primitives)
│   │   ├── __init__.py
│   │   └── kernel/
│   │       ├── ids.py                        ← Base typed-ID classes
│   │       ├── timestamps.py
│   │       └── result.py                     ← Result[T, E] for explicit error handling
│   │
│   └── taxonomies/                           ← YAML rule files
├── tests/                                    ← mirror hexagonal layers
│   ├── domain/                               ← pure domain tests (no I/O, fast)
│   ├── application/                          ← use-case tests with in-memory port fakes
│   ├── infrastructure/                       ← adapter integration tests
│   ├── interfaces/                           ← CLI tests
│   ├── library/                              ← per-mutation fixtures + tests
│   ├── fixtures/                             ← synthetic + anonymized real workflows
│   ├── regression/                           ← snapshot tests per release
│   ├── adversarial/                          ← designed to break each mutation
│   └── performance/                          ← load + budget assertions
├── docs/
│   ├── SDD.md                        ← This document
│   ├── README.md
│   ├── CONTRIBUTING.md
│   ├── ONBOARDING.md
│   ├── adr/                          ← Architecture Decision Records
│   │   ├── 001-no-llm.md
│   │   ├── 002-dag-vs-list.md
│   │   ├── 003-hash-chain-provenance.md
│   │   └── …
│   ├── runbooks/                     ← One per paging alarm
│   ├── examples/                     ← Real workflow before/after diffs
│   ├── mutation_authoring_guide.md
│   └── architecture/                 ← Diagrams (PNG + source)
├── scripts/                          ← Operational scripts
│   ├── seed_test_corpus.py
│   ├── run_regression.py
│   └── audit_export_cli.py
├── pyproject.toml                    ← Packaging + deps
├── README.md
├── LICENSE
├── CLAUDE.md                         ← Repo-specific Claude Code instructions
├── Makefile                          ← Common dev commands
├── .github/
│   └── workflows/
│       ├── test.yml                  ← CI: lint + type + tests
│       ├── release.yml               ← Tag-driven PyPI publish
│       └── docs.yml                  ← Build & deploy docs
├── .gitignore
└── .pre-commit-config.yaml
```

### 9.2 Build system

- **Build backend**: `hatchling` via `pyproject.toml`
- **Python**: 3.11+ (matches `matebackend`'s 3.13 target with backward compat)
- **Dependency manager**: `uv` (fast, deterministic resolution)
- **Lockfile**: `uv.lock` committed
- **Optional extras**: `[viz]` for graphviz, `[plugins]` for plugin loader, `[marketplace]` for DP libs

### 9.3 Pinned dependencies

| Purpose | Library | Why |
|---|---|---|
| Data validation | `pydantic ≥ 2.0` | IR typing + serialization |
| SQLite ops | stdlib | provenance, KG, weights |
| Stats / ML | `numpy`, `scipy.stats`, `scikit-learn` (isotonic) | calibration, GA, clustering |
| YAML | `pyyaml` | taxonomies |
| Hashing | stdlib `hashlib` | hash chain |
| Graph viz (optional) | `graphviz` | DAG rendering |
| Differential privacy (optional) | `opendp` | marketplace audit |
| CLI | `click` | uniform CLI |
| Logging | stdlib + `structlog` | structured logs |

### 9.4 CI workflow

`.github/workflows/test.yml`:
- matrix: Python 3.11, 3.12, 3.13 × Linux, macOS, Windows
- steps: lint (`ruff`), type check (`mypy --strict`), unit tests (`pytest`), regression tests, performance budget assertions
- coverage gate: ≥90% line, ≥85% branch
- fail on: any LLM-related dependency added (regex check in CI)

### 9.5 Code review checklist (enforced in PR template)

- [ ] `detect()` is pure (no DB writes, no network, no LLM)
- [ ] `apply()` has no LLM calls (verifier blocks merges with LLM imports)
- [ ] All 4 test scenarios present: 0 matches, 1 match, multiple matches, verifier-fail
- [ ] Verifier covers ALL output mutations the apply could produce
- [ ] Risk level honest (no high-risk marked safe)
- [ ] Docstring includes ≥1 worked example with input → output diff
- [ ] Provenance fields populated correctly
- [ ] Performance budget annotation present

### 9.6 Developer commands (Makefile)

```
make install        # uv sync
make test           # pytest with coverage
make lint           # ruff check + ruff format --check
make type           # mypy --strict
make regression     # snapshot tests on real-workflow corpus
make perf           # performance budget assertions
make docs           # build docs site
make ship           # full: lint + type + test + regression + perf
make new-mutation NAME=foo   # scaffold a new mutation from template
```

---

## 9.7 DDD Building Blocks — definitions + concrete mapping

Each building block has a precise role. Below: the building block, its DDD-canonical definition, and how it maps to the workflow_mutation domain.

### 9.7.1 Entities — identity + lifetime
Objects defined by identity, not attributes. Two `Workflow`s with identical content but different `WorkflowId`s are *different*.

| Our entity | Identity | Lifetime |
|---|---|---|
| `Workflow` | `WorkflowId` | from extraction → through N mutation passes → archived |
| `MutationRun` | `MutationRunId` | one pass: created → plan-built → applied → persisted |
| `ApprovalRequest` | `ApprovalRequestId` | pending → granted / rejected / expired |
| `Lineage` | `WorkflowId` (shared with Workflow) | grows forever as mutations stack |

### 9.7.2 Value Objects — immutable, no identity
Equal-by-value. Replaced, never modified.

`Step`, `Edge`, `Trigger`, `WorkflowParameter`, `OutputSpec`, `EffectSpec`, `Match`, `StepDiff`, `MutationResult`, `VerificationResult`, `Policy`, `RiskLevel`, `ConfidenceScore` (raw + calibrated), `NumericEvidence`, and **typed IDs**: `WorkflowId`, `StepId`, `MutationRunId`, `RowHash`. Typed IDs are critical — they prevent ever passing a `WorkflowId` where a `StepId` is expected.

### 9.7.3 Aggregates — consistency boundaries
A cluster of entities + value objects treated as a unit for the purpose of data changes. One **aggregate root** controls access to internal members.

| Aggregate root | Boundary |
|---|---|
| `Workflow` | Workflow + Steps + Edges + OutputSpec + EffectSpec (changes to any of these go through the root) |
| `MutationRun` | MutationRun + applied mutations + provenance refs |

### 9.7.4 Domain Events — facts that happened
Past-tense, named after what *occurred*. Immutable. Carry minimum data needed by consumers.

Full event catalog (Section 9.8 below).

### 9.7.5 Domain Services — operations not belonging to any entity
Stateless services for logic that doesn't fit naturally in any single entity.

- `WorkflowVerifier` — runs tier-1 + tier-2 invariants against a (before, after) pair
- `PlanBuilder` — builds a plan from workflow + policy + registry
- `LineageTreeBuilder` — reconstructs lineage from provenance rows
- `EssentialityEvaluator` — counterfactual essentiality scoring per step

### 9.7.6 Specifications — encapsulated business rules
Predicate objects answering "does this thing satisfy rule X?". Composable via AND/OR/NOT.

| Specification | What it checks |
|---|---|
| `OutputPreservedSpec` | Every output_spec entry has a producing surviving step |
| `EffectPreservedSpec` | Every effect_set entry still fires |
| `CausalChainIntactSpec` | Every effect's input chain reachable |
| `DurationSaneSpec` | Total observed duration drop ≤ threshold |
| `ConfidenceProtectedSpec` | No high-confidence step removed by safe mutation |
| `HighEssentialitySpec` | Step's counterfactual essentiality > threshold |
| `CanApplyMutationSpec` | Policy + risk + state allow this mutation |
| `RequiresApprovalSpec` | Risk level + policy requires human approval |

### 9.7.7 Factories — complex construction
- `WorkflowFactory.from_pdd_row(...)` — assembles a Workflow aggregate from matebackend's pdd_instance + pdd_execution_step rows
- `MutationRunFactory.new(...)` — creates a fresh MutationRun with a generated ID and timestamp
- `LineageFactory.from_provenance(...)` — reconstructs lineage from ordered provenance entries

### 9.7.8 Exceptions — domain-specific errors
One file per error type for clarity and easy import. All inherit from `DomainError`.

`WorkflowNotFound`, `PolicyViolation`, `MutationConflict`, `VerifierFailed`, `ApprovalTimeout`, `RollbackImpossible`, `BudgetExhausted`.

### 9.7.9 Protocols — type contracts
- `Mutation` — every library mutation implements this (detect/apply/verify + name/version/risk)

### 9.7.10 Bounded Context

This SDK is **one bounded context** ("Workflow Mutation"). It has well-defined boundaries with:
- **Upstream**: matebackend's `workflows.db` (read-only) — anti-corruption layer via `SQLiteWorkflowRepository`
- **Downstream**: Gate 3 (agent builder) — writes back through existing schema fields; no contract change
- **Sibling**: matebackend's benchmark — invokes our `MutateWorkflow` use case directly

Within our context, the DDD building blocks above keep concerns crisp.

---

## 9.8 Domain Events — full catalog + event flow

### 9.8.1 Event base
Every event carries `event_id`, `occurred_at`, `aggregate_id`, `aggregate_type`. Events are immutable value objects. They live in `domain/events/` and are emitted by use cases and entities; handlers in `application/handlers/` react.

### 9.8.2 Event catalog

| Event | Emitted by | Carried data | Handlers |
|---|---|---|---|
| `WorkflowLoaded` | `MutateWorkflow` use case | workflow_id, source_pdd_id | metrics, logging |
| `PlanBuilt` | `PlanBuilder` service | workflow_id, mutation_count, plan_score_total | metrics |
| `MutationApplied` | `ApplyPlan` use case | mutation_run_id, mutation_name, workflow_id, diff_count, confidence_calibrated | provenance persist, outcome-attribution prep |
| `MutationRolledBack` | `Rollback` use case | provenance_entry_id, rollback_reason | provenance persist, metrics |
| `VerifierFailed` | `ApplyPlan` use case | mutation_name, tier (1 or 2), failure_reasons | metrics, alarms |
| `ApprovalRequested` | `ApplyPlan` use case | approval_request_id, mutation_name, risk, diff_summary | notify analyst, queue insert |
| `ApprovalGranted` | `Approve` command handler | approval_request_id, approved_by | apply mutation, weight update |
| `ApprovalRejected` | `Reject` command handler | approval_request_id, approved_by, reason | weight update (penalty), metrics |
| `ApprovalExpired` | scheduled job | approval_request_id | escalate / mark rejected by default |
| `OutcomeIngested` | `IngestOutcome` use case | mutation_run_id, outcome_signal (success_rate, step_delta, …) | weights update, calibration trigger |
| `WeightUpdated` | `OutcomeAttribution` service | mutation_name, α, β, posterior_mean | metrics, possibly auto-blocklist |
| `CalibrationRecomputed` | scheduled job | mutation_name, ECE, brier | metrics |
| `AnomalyFlagged` | cross-staff analyzer | workflow_id, role, z_score | analyst inbox insert |
| `AutoBlocklistEvent` | weight-update handler | mutation_name, posterior_mean, n_samples | metrics, alarm, blocklist update |
| `TemplatePromoted` | evolutionary engine | template_id, fitness_score | catalog update, analyst notify |
| `ChainIntegrityFailed` | `VerifyChain` query | first_bad_row_id, expected_hash, actual_hash | page on-call, freeze writes |

### 9.8.3 Event bus

`application.ports.infrastructure.EventBus` is the port; implementations:
- `infrastructure.messaging.InMemoryEventBus` — synchronous dispatch (dev + tests)
- `infrastructure.messaging.PersistentEventBus` — SQLite outbox pattern (production)

Use cases dispatch events; handlers register at composition-root time. Handlers run AFTER the use case's transaction commits (outbox guarantees at-least-once delivery).

---

## 9.9 Commands and Queries — CQRS-lite

Write paths use **Commands** (intent objects). Read paths use **Queries** (filter objects). Use cases map 1:1 to one Command or one Query.

| Command | Use case | Effect |
|---|---|---|
| `MutateWorkflowCommand(workflow_id, policy_name)` | `MutateWorkflow.execute(cmd)` | applies plan + provenance |
| `PlanMutationsCommand(workflow_id, policy_name)` | `PlanMutations.execute(cmd)` | dry-run, no writes |
| `ApplyPlanCommand(plan)` | `ApplyPlan.execute(cmd)` | applies an already-built plan |
| `RollbackCommand(provenance_entry_id)` | `Rollback.execute(cmd)` | reverses a mutation |
| `IngestOutcomeCommand(workflow_id, signal)` | `IngestOutcome.execute(cmd)` | updates Bayesian weights |
| `ApproveCommand(approval_request_id, approved_by)` | `Approve.execute(cmd)` | grants pending approval |
| `RejectCommand(approval_request_id, approved_by, reason)` | `Reject.execute(cmd)` | denies pending approval |

| Query | Use case | Returns |
|---|---|---|
| `GetProvenanceQuery(workflow_id)` | `GetProvenance.execute(q)` | list[ProvenanceEntry] |
| `ListPendingApprovalsQuery(filters)` | `ListPendingApprovals.execute(q)` | list[ApprovalRequest] |
| `VerifyChainQuery()` | `VerifyChain.execute(q)` | ChainIntegrityReport |
| `GetLineageQuery(workflow_id)` | `GetLineage.execute(q)` | LineageTree |
| `AnalyzeCrossStaffQuery(role)` | `AnalyzeCrossStaff.execute(q)` | ClusterReport |
| `MineTemplatesQuery(scope)` | `MineTemplates.execute(q)` | list[TemplateCandidate] |

Why CQRS-lite: it forces explicit input shapes, simplifies use-case signatures (one input, one output), and makes audit trails (logging the Command) trivial.

---

## 9.10 Unit of Work — transaction boundaries

`application.services.UnitOfWork` is an abstract context manager that wraps all writes inside one transaction:

```
with unit_of_work as uow:
    workflow = uow.workflow_repo.get(...)
    ...
    uow.provenance_repo.append(...)
    uow.weights_repo.update(...)
    uow.commit()       # atomic across all repositories within the UoW
```

Implementations:
- `infrastructure.persistence.sqlite.SqliteUnitOfWork` — single SQLite transaction across mutations.db tables
- `infrastructure.persistence.memory.MemoryUnitOfWork` — for tests; rollback is a no-op

This isolates multi-write semantics from individual repositories.

---

## 10. High-Level Architecture

```
                  ┌────────────────────────────────────────────────┐
                  │       workflow_mutation SDK (v4.0 PURE)        │
                  │              ZERO OUTBOUND CALLS               │
                  │                                                │
   Workflow ID ──►│  ┌────────┐                                    │
                  │  │ Loader │                                    │
                  │  └───┬────┘                                    │
                  │      ▼                                         │
                  │  ┌─────────────┐  ┌──────────────┐             │
                  │  │   Planner   │◄─┤    Policy    │             │
                  │  └──────┬──────┘  └──────────────┘             │
                  │         │                ▲                     │
                  │         │           ┌────┴──────────┐          │
                  │         │           │ Weights (Beta)│          │
                  │         │           │ + Calibration │          │
                  │         │           └───────────────┘          │
                  │         ▼                                      │
                  │  ┌─────────────┐                               │
                  │  │   Applier   │                               │
                  │  └──────┬──────┘                               │
                  │         ▼                                      │
                  │  ┌─────────────────────────────────┐           │
                  │  │ Verifier — Tier 1 + 2           │           │
                  │  │   (structural + semantic)       │           │
                  │  └──────┬──────────────────────────┘           │
                  │         ▼                                      │
                  │  ┌──────────────────────────────────┐          │
                  │  │  Risk gate                       │          │
                  │  │  safe / low → auto-apply         │          │
                  │  │  medium/high → approval queue    │          │
                  │  └──────┬───────────────────────────┘          │
                  │         ▼                                      │
                  │  ┌──────────────────────────────────┐          │
                  │  │  Human approval queue            │          │
                  │  └──────┬───────────────────────────┘          │
                  │         ▼                                      │
                  │  ┌──────────────────────────────────┐          │
                  │  │  Provenance Store (hash-chain)   │          │
                  │  └──────┬───────────────────────────┘          │
                  │         │                                      │
                  │         ▼   ┌───────────────────┐              │
                  │         └──►│ Outcome Loop      │◄─────────────│── Agent results
                  │             │ (Bayesian+Shapley)│              │
                  │             └─────────┬─────────┘              │
                  │                       │                        │
                  │                       ▼                        │
                  │         ┌──────────────────────────┐           │
                  │         │ Calibration (isotonic)   │           │
                  │         └──────────────────────────┘           │
                  │                                                │
                  │  ┌──────────────────────────────────────────┐  │
                  │  │     Cross-Staff Analysis Layer           │  │
                  │  └──────────────────────────────────────────┘  │
                  │                                                │
                  │  ┌──────────────────────────────────────────┐  │
                  │  │     Workflow Knowledge Graph             │  │
                  │  └──────────────────────────────────────────┘  │
                  │                                                │
                  │  ┌──────────────────────────────────────────┐  │
                  │  │     Evolutionary Search (offline)        │  │
                  │  └──────────────────────────────────────────┘  │
                  │                                                │
                  │  ┌──────────────────────────────────────────┐  │
                  │  │     Cross-Tenant Marketplace (opt-in)    │  │
                  │  └──────────────────────────────────────────┘  │
                  │                                                │
                  │  ┌──────────────────────────────────────────┐  │
                  │  │     Lineage Tracker                      │  │
                  │  │     Plugin System                        │  │
                  │  │     Visualization                        │  │
                  │  │     Counterfactual Analysis              │  │
                  │  │     Statistical Significance Gates       │  │
                  │  │     Performance Profiler                 │  │
                  │  │     Audit Export                         │  │
                  │  └──────────────────────────────────────────┘  │
                  │                                                │
                  │  ┌──────────────────────────────────────────┐  │
                  │  │     Mutation Library (25 catalog)        │  │
                  │  │     Primitive Library (~50 algorithms)   │  │
                  │  │     Mutation DSL                          │  │
                  │  │     Taxonomy Registry (7 YAML files)     │  │
                  │  └──────────────────────────────────────────┘  │
                  └────────────────────────────────────────────────┘
                                  │
                                  ▼
            Mutated workflow written back into existing matebackend schema:
            pdd_execution_step, pdd_instance, workflow_inefficiency_classifications
                                  │
                                  ▼
                        Gate 3 (Agent Build) reads unchanged
```

---

## 11. Workflow IR (Rich Typed DAG)

Workflow = DAG `G = (V, E)` with typed steps and typed edges.

**Workflow fields:**
| Field | Purpose |
|---|---|
| `id`, `name`, `goal` | identity (goal text never modified by mutation) |
| `source_user`, `source_pdd_id` | provenance back-pointers to `matebackend/workflows.db` |
| `trigger` | when to fire (manual/cron/event/webhook + rationale) |
| `parameters` | extractable inputs |
| `steps` | ordered DAG nodes |
| `edges` | DAG edges with kind |
| `output_spec` | declared outputs the workflow produces |
| `effect_set` | declared external effects (API calls, file writes, messages) |
| `metadata` | ROI, FTE, bucket, lineage_id, mutation history |

**Step fields** (the richness enables deterministic detection):
| Field | Purpose |
|---|---|
| `id` | stable across mutations |
| `action_type` | click / type / navigate / api_call / scroll / select / wait / decision |
| `target_kind` | button / link / input / menu / url / api_endpoint |
| `target_hash` | deterministic hash of (selector + url + dom path) |
| `app_family` | browser / spreadsheet / email / chat / file_explorer / IDE |
| `domain` | URL host or app identifier |
| `payload_size` | bytes |
| `duration_observed_ms` | wall-clock dwell time |
| `preceded_by_idle` | bool |
| `caused_state_change` | bool |
| `is_destructive` | from taxonomy lookup |
| `has_input_data` | bool |
| `data_lineage` | list[step_id] |
| `confidence` | extractor confidence |
| `causality_score` | optional, from counterfactual analysis |
| `source_event_ids` | back-pointer to events table |
| `tags` | dict[str, str] |
| `cluster_id` | back-pointer to cross-staff cluster |
| `template_id` | back-pointer to induced template |

**Edge kinds:** data (output → input), temporal (must-precede), conditional (branch).

**Invariants:** acyclic; all prerequisites in V; topological order preserved unless restructurer reorders; IDs stable across mutations unless removed; IR immutable.

---

## 12. Primitives Library (~50 deterministic algorithms)

### Graph (8)
`topological_order`, `find_independent_paths`, `find_articulation_points`, `find_subgraph_matches` (isomorphism), `compute_betweenness_centrality`, `path_count`, `find_strongly_connected_components`, `find_dag_diameter`

### Sequence (8)
`find_runs`, `find_repeated_subsequences`, `longest_common_subsequence`, `edit_distance`, `find_retry_pattern`, `run_length_encode`, `suffix_array_repeats`, `n_gram_frequency`

### Statistical / temporal (7)
`detect_cadence` (periodogram), `time_of_day_histogram`, `day_of_week_distribution`, `extract_varying_values`, `compute_quantiles`, `seasonality_decomposition`, `outlier_zscore`

### Cross-staff / clustering (4)
`cluster_workflows_by_role` (DBSCAN), `induce_canonical_template` (LCS + subgraph), `peer_consensus_score`, `detect_anomaly_vs_peers`

### Information-theoretic (3)
`sequence_entropy`, `mutual_information`, `compressibility_score`

### Preservation (5) — semantic anchors for tier-2 verifier
`compute_output_set`, `compute_effect_set`, `outputs_preserved`, `effects_preserved`, `causal_chain_intact`

### Lookup / indexing (7)
`lookup_taxonomy`, `lookup_api_swap`, `lookup_destructive`, `index_by_action_type`, `index_by_app`, `bloom_filter_seen`, `locality_sensitive_hash`

### Knowledge graph (5)
`kg_query`, `kg_neighbors`, `kg_shortest_path`, `kg_pagerank`, `kg_induced_subgraph`

### Calibration (3)
`calibrate_isotonic`, `apply_calibration`, `calibration_error` (Brier / ECE)

### Counterfactual (3)
`simulate_removal(step)` → returns hypothetical state, `score_step_essentiality`, `compute_causality_score`

Each primitive: ~50 lines, unit-tested, deterministic. A new mutation typically composes 2–4 primitives in 10–30 lines.

---

## 13. Mutation DSL — Declarative Authoring

For simple mutations, no Python required. Author in YAML:

```yaml
name: remove_idle_gap
risk: safe
version: "1.0.0"

detect:
  primitive: find_runs
  args:
    predicate:
      field: preceded_by_idle
      op: eq
      value: true
    min_length: 1

apply:
  operation: remove_steps
  target: matched_steps

verify:
  tier1: structural
  tier2:
    - output_preserved
    - effect_preserved
    - duration_delta_max_pct: 30

rationale_template: "Removed {count} idle-prefixed step(s)"
```

This compiles to a real `Mutation` instance via `dsl.compile_yaml(path)`. Useful for analysts and ops; full Python class still available for complex logic.

---

## 14. Taxonomy Registry

YAML files, analyst-editable, PR-reviewed:

- `destructive_actions.yaml` — click/type targets considered destructive (delete, send, post, drop)
- `form_fill_patterns.yaml` — sequence templates for form interactions
- `api_swap_registry.yaml` — UI patterns ↔ API equivalents per tool (ChipChip-specific in Section 40)
- `trigger_action_taxonomy.yaml` — actions implying scheduling intent
- `tool_capabilities.yaml` — per-tool API + integration registry
- `role_workflow_priors.yaml` — what each role typically does (cross-staff defaults)
- `industry_template_library.yaml` — domain-specific templates (finance, support, HR)

---

## 15. Mutation Catalog (25 deterministic mutations)

### 15.1 Pruners — REMOVE (safe)
`remove_interruption`, `remove_idle_gap`, `remove_dead_end_click`, `remove_back_navigation`, `remove_duplicate_refresh`, `remove_aborted_subworkflow`, `remove_observation_only`

### 15.2 Compressors — MERGE (low)
`merge_repeated_loop`, `merge_adjacent_typing`, `merge_retries`, `merge_form_fill`, `merge_navigation_chain`, `merge_copy_paste_pair`

### 15.3 Enrichers — ADD (medium)
`infer_trigger`, `infer_data_binding`, `insert_guard`, `insert_notification`, `insert_error_handler`

### 15.4 Transformers — SWAP / REWRITE (high, approval-gated)
`swap_ui_to_api`, `swap_manual_to_formula`, `parameterize_for_reuse`, `swap_polling_to_event`

### 15.5 Restructurers — REORDER / SPLIT (medium)
`parallelize_independent`, `extract_reusable_template`, `hoist_common_prefix`, `inline_trivial_subworkflow`, `split_mixed_concerns`

### 15.6 Cross-Staff Specials (medium)
`align_to_peer_template`, `propagate_peer_trigger`, `flag_anomaly`, `borrow_peer_optimization`

All deterministic. All explainable from numeric evidence.

---

## 16. Verifier — Two Strong Deterministic Tiers

### Tier 1 — Structural Integrity (always, ~1ms)
DAG acyclic; no broken prerequisites; no removed parameter consumed downstream; goal text unchanged; topological order valid; hash chain prev_hash valid.

### Tier 2 — Semantic Preservation (always, ~10ms)
- **Output preservation** — every `output_spec` entry must be producible from a surviving step
- **Effect preservation** — every `effect_set` entry must still happen (or be replaced by equivalent)
- **Causal chain integrity** — every effect's required input data still reachable
- **Duration sanity** — total observed duration drop ≤80%
- **Step-count sanity** — drop ≤50% (or flag for analyst review)
- **Action taxonomy invariants** — submit retains input chain, destructive retains validation
- **Confidence preservation** — high-confidence steps not removed by safe-risk mutations

### Why tier-1 + tier-2 is sufficient
| Failure mode an LLM judge would catch | How tier-1 + tier-2 catches it |
|---|---|
| Removed step downstream needed | Tier 1: prerequisites |
| Merge lost real work | Tier 2: duration / output drop |
| API swap missing parameters | Tier 2: effect_set mismatch |
| Synthesizer invents fake behavior | (excluded from catalog) |
| Goal drift | Tier 1: goal text unchanged + output_spec preserved |

Human approval queue is the final semantic judge for risk ≥ medium.

---

## 17. Planner, 18. Applier, 19. Provenance Store, 20. Outcome Loop, 21. Cross-Staff, 22. Knowledge Graph, 23. Calibration, 24. Evolutionary, 25. Marketplace

(Identical to v3.2 — all deterministic, no LLM. See v3.2 doc for full details. Brief recap:)

- **Planner**: deterministic; same workflow + policy + weights → same plan
- **Applier**: apply each plan item, verify, roll back failures, mark medium+ pending approval
- **Provenance Store**: append-only, hash-chained, in dedicated `mutations.db`
- **Outcome Loop**: Bayesian Beta posteriors + Shapley attribution; nightly batch; auto-blocklist below threshold
- **Cross-Staff Analysis**: DBSCAN clusters, LCS templates, z-score anomalies, peer consensus
- **Knowledge Graph**: heterogeneous nodes (employee/workflow/tool/time/dept/tenant), edges, fast queries
- **Calibration**: isotonic regression on outcomes per mutation, nightly recalibrate
- **Evolutionary**: GA with `fitness = w1·verifier_pass + w2·agent_success + w3·step_reduction - w4·risk`
- **Marketplace**: opt-in DP + k-anonymity, anonymized templates only

---

## 26. Active Learning Approval Loop (NEW)

The approval queue isn't just a gate — it's a labeling pipeline.

### Loop
1. Mutation flagged for approval (risk ≥ medium)
2. Analyst sees diff + rationale + numeric evidence + peer consensus
3. Analyst approves or rejects + optional comment
4. Decision feeds the Bayesian outcome loop **immediately** (not just downstream agent success)
5. After N approvals (default 50), per-mutation rejection rate becomes a confidence prior

### Effect
- Mutations consistently rejected by analysts get auto-blocklisted before reaching downstream
- Mutations consistently approved get their risk lowered (medium → low) after evidence threshold
- The system learns ChipChip-specific preferences without LLM

### Storage
`approval_decisions` table in `mutations.db` with reviewer, comment, mutation_run_id, timestamp.

---

## 27. Workflow Lineage Tracking (NEW)

Every workflow can be mutated multiple times across multiple passes. Lineage tracking maintains the full chain.

### Data model
- Each `MutatedWorkflow` carries a `lineage_id` (UUID) and `parent_workflow_id`
- Provenance entries link via `lineage_id`
- Querying: `get_lineage(workflow_id)` returns full ancestry tree

### Use cases
- Audit: "show every change ever made to workflow X"
- Rollback: "revert to the version before mutation Y was applied"
- Comparison: "how did this workflow evolve over 6 months?"
- A/B: "compare two mutation chains applied to the same parent workflow"

---

## 28. Mutation Plugin System (NEW)

3rd-party mutations distributed as Python packages.

### Plugin manifest (`plugin.yaml`)
```yaml
name: chipchip_finance_mutations
version: "1.0.0"
author: "ChipChip Internal"
signature: <ed25519 signature>
mutations:
  - chipchip_payroll_clean
  - chipchip_vat_filing_optimize
```

### Loading
1. Plugin discovered via `entry_points` in `pyproject.toml`
2. Signature verified against allowed-author key registry
3. Mutations registered to the central registry
4. Failures isolated — bad plugin doesn't crash the SDK

### Security
- Code signing mandatory (ed25519)
- Sandbox: plugins can ONLY call public SDK API; no `os.system`, no file I/O outside scratch dir
- CI gate: plugin must pass full test suite before publish

---

## 29. Workflow Visualization (NEW)

The IR is a DAG; renders trivially.

### Outputs
- **Graphviz DOT** — text representation
- **SVG / PNG** — for dashboard rendering
- **Mermaid** — for embedding in markdown / docs
- **Interactive HTML** — D3-based, click step → see metadata

### Diff rendering
- Before / after side-by-side
- Removed steps in red, added in green, modified in yellow
- Hover for mutation rationale

### CLI
```
python -m workflow_mutation visualize <workflow_id> --format svg --diff
```

---

## 30. Counterfactual Analysis (NEW)

For each step, "what would happen if this step didn't exist?"

### Primitive
`simulate_removal(workflow, step_id) → CounterfactualResult`

Returns:
- Whether downstream steps still have their inputs
- Whether outputs are still producible
- Whether effects still fire
- `essentiality_score` — 0.0 (removable) to 1.0 (load-bearing)

### Uses
- Powers `remove_dead_end_click` smarter
- Verifier tier-2 uses essentiality to reject removal of high-essentiality steps
- Analysts can pre-mark steps as "essential" → mutations skip them

---

## 31. Statistical Significance Gates (NEW)

Outcome-driven weight updates and auto-blocklist decisions only fire after statistical significance.

### Rules
- Auto-blocklist a mutation only after **N ≥ 50 outcome samples AND posterior credible interval excludes 50% threshold**
- Promote a mutation to lower risk only after **N ≥ 100 AND lower CI bound > 0.7**
- Promote an evolved chain to catalog only after **fitness CI excludes parent's fitness CI**

### Math
- Beta posteriors → credible intervals
- Two-sample tests for A/B
- Multiple-comparison correction (Bonferroni) when comparing many mutations

### Effect
- No flapping mutations (one bad day doesn't blocklist)
- No false-positive promotions
- Defensible quantitative basis for every policy change

---

## 32. Performance Profiler (NEW)

Built into every primitive and mutation.

### Annotations
```python
@profile_primitive("graph.find_independent_paths")
def find_independent_paths(dag): ...
```

### Output
- Per-primitive p50/p95/p99 latency
- Per-mutation total time + breakdown by primitive
- Memory peak per workflow
- Cache hit rates (calibration cache, KG query cache)

### Dashboard
`/profiler` endpoint surfaces:
- Slowest primitives across the last 24h
- Mutations whose p99 exceeds budget
- Workflows that triggered memory peaks

Helps identify which primitives need optimization.

---

## 33. Policy

Built-in named policies:
- `safe_only` — risk=safe only (DEFAULT)
- `standard` — safe + low + medium with human approval ≥ medium
- `aggressive` — all risks, approval mandatory for high
- `audit_only` — detect, don't apply
- `explore` — biased toward novel mutations (used in A/B + evolution)
- `peer_aligned` — biased toward cross-staff mutations

**Policy fields:** `max_risk`, `blocklist`, `allowlist`, `min_calibrated_confidence`, `require_approval_above`, `max_duration_drop_pct`, `auto_blocklist_threshold`, `enable_cross_staff_mutations`, `enable_marketplace_borrowing`, `enable_evolutionary`, `tenant_id`, `plugin_allowlist`.

---

## 34. A/B Testing Framework

Define control + treatment policies, workflow set, duration. Randomized assignment per workflow. Metrics: agent success, application rate, user feedback, calibration error. Statistical significance from two-sample Bayesian posterior test.

---

## 35. Multi-Tenancy

Per-tenant policy isolation. Per-tenant provenance (filtered at storage layer). Per-tenant calibration curves and Bayesian weights. Tenant-scoped knowledge graph queries. Marketplace explicit opt-in per tenant.

---

## 36. API Surface

### Python API
- `mutate_workflow(workflow_id, policy=..., approve_callback=None) → MutationResult`
- `plan_mutations(workflow_id, policy=...) → Plan`
- `apply_plan(plan, approve_callback=None) → MutationResult`
- `rollback(provenance_entry_id) → MutationResult`
- `list_pending_approvals(filters=...) → list[ProvenanceEntry]`
- `get_provenance(workflow_id) → list[ProvenanceEntry]`
- `verify_provenance_chain(workflow_id) → ChainIntegrityReport`
- `get_lineage(workflow_id) → LineageTree`
- `ingest_outcome_signal(workflow_id, signal) → None`
- `run_experiment(control, treatment, set, duration) → ExperimentReport`
- `mine_templates(set, scope) → list[TemplateCandidate]`
- `analyze_cross_staff(role) → ClusterReport`
- `kg_query(query) → list[Node]`
- `calibrate_now() → CalibrationReport`
- `evolve_chain(workflow_id, generations) → EvolutionReport`
- `marketplace_export(template_id) → MarketplaceEntry`
- `marketplace_search(filters) → list[MarketplaceEntry]`
- `bulk_mutate(workflow_ids, policy, parallelism=4) → BulkReport`
- `visualize(workflow_id, format='svg') → bytes`
- `counterfactual(workflow_id, step_id) → CounterfactualResult`
- `export_audit_report(workflow_id, format='csv') → bytes`

---

## 37. Public API Contracts (strengthened)

Every public function has a strict contract:

### `mutate_workflow(workflow_id, policy='safe_only', approve_callback=None) → MutationResult`

**Pre-conditions**
- `workflow_id` exists in `matebackend/workflows.db`
- IR loadable (DAG valid)
- No pending approval for this workflow on the same `mutation_run_id`

**Post-conditions**
- New provenance entry written (status: applied / pending_approval / rolled_back / no-op)
- Mutated workflow returned with `lineage_id` updated
- If status=applied: target schema fields in `workflow_inefficiency_classifications` updated
- No side effects on failure (full rollback)

**Errors**
| Error | When |
|---|---|
| `WorkflowNotFound` | workflow_id doesn't exist or PDD missing |
| `PolicyViolation` | policy blocks all available mutations |
| `MutationConflict` | overlapping mutations couldn't be resolved |
| `VerifierFailed` | structural or semantic preservation broke |
| `ApprovalTimeout` | approval queue didn't resolve in policy's TTL |
| `RollbackImpossible` | provenance chain hash mismatch |
| `BudgetExhausted` | bulk operation hit configured cap |

**Idempotency**
Calling twice with the same workflow_id + policy is safe; second call short-circuits if no new mutations apply.

**Side effects**
- Writes 1+ rows to `mutations.db.workflow_mutations`
- Optionally writes rows to `mutations.db.approval_decisions`
- Reads (read-only) from `matebackend/workflows.db` + `cross_staff_clusters`
- Writes mutated fields to `workflow_inefficiency_classifications` (configurable: in-place vs new row)

Every other public function has an equivalent contract block in the docstring.

---

## 38. CLI

```
python -m workflow_mutation mutate <workflow_id> --policy <name> [--dry-run] [--approve]
python -m workflow_mutation plan <workflow_id>
python -m workflow_mutation rollback <entry_id>
python -m workflow_mutation list-pending [--tenant <id>]
python -m workflow_mutation mine-templates [--since <date>]
python -m workflow_mutation analyze-cross-staff --role <name>
python -m workflow_mutation calibrate
python -m workflow_mutation evolve <workflow_id> --generations 20
python -m workflow_mutation verify-chain <workflow_id>
python -m workflow_mutation bulk-mutate --input <ids.txt> --parallelism 4
python -m workflow_mutation visualize <workflow_id> --format svg --output diff.svg
python -m workflow_mutation counterfactual <workflow_id> --step <step_id>
python -m workflow_mutation export-audit <workflow_id> --format pdf
python -m workflow_mutation new-mutation <name> --template pruner
python -m workflow_mutation lint-taxonomy <file>
```

---

## 39. Configuration

```yaml
workflow_mutation.yaml:
  default_policy: safe_only
  provenance_db_path: ./mutations.db
  matebackend_workflows_db_path: ../matebackend/workflows.db
  taxonomy_dir: ./workflow_mutation/taxonomies/

  verifier:
    max_duration_drop_pct: 80
    confidence_protection_threshold: 0.9

  cross_staff:
    enabled: true
    cluster_min_size: 3
    anomaly_zscore_threshold: 2.0

  knowledge_graph:
    enabled: true
    incremental_update_cadence: hourly

  calibration:
    enabled: true
    update_cadence: nightly
    min_samples_for_calibration: 50

  outcome_loop:
    enabled: true
    update_cadence: nightly
    auto_blocklist_threshold: 0.4
    auto_blocklist_min_samples: 50
    significance_alpha: 0.05

  evolutionary:
    enabled: false
    generations_per_run: 20
    population_size: 50

  marketplace:
    enabled: false
    differential_privacy_epsilon: 1.0
    k_anonymity_minimum: 5

  plugins:
    enabled: false
    signature_keys_dir: ./trusted_keys/

  approval:
    notify_channel: slack#mutation-approvals
    auto_expire_days: 7

  tenancy:
    mode: multi

  profiler:
    enabled: true
    log_slow_threshold_ms: 100
```

---

## 40. ChipChip Tooling Registry (NEW)

The `api_swap_registry.yaml` ships with concrete ChipChip entries:

| Tool | API endpoint | Scopes | Status |
|---|---|---|---|
| QuickBooks Online | `https://quickbooks.api.intuit.com/v3/company/{id}` | invoices, customers, payments | production |
| Telegram Bot | `https://api.telegram.org/bot{token}` | sendMessage, sendDocument | production |
| Gmail (Watch + Send) | `https://gmail.googleapis.com/gmail/v1/users/me` | read, send | production |
| Google Sheets | `https://sheets.googleapis.com/v4/spreadsheets/{id}` | read, batch_update | production |
| Google Docs | `https://docs.googleapis.com/v1/documents/{id}` | read, update | production |
| ChipChip Supply | `https://supply.chipchip.social/api` | bulk_payment, approval | production |
| eTax Portal | manual UI only | — | UI-only (no API available) |
| RingCloud | `https://ringcloud.com/api/v2` | log_call, fetch_recording | production |
| Slack | `https://slack.com/api` | postMessage, files.upload | production |
| Calendly / Google Calendar | `https://www.googleapis.com/calendar/v3` | events, reminders | production |
| Postman / API testing | Postman CLI `newman` | run_collection | dev |
| Docker | `docker` CLI | container ops | dev |
| Figma | `https://api.figma.com/v1` | files, comments | production |
| LinkedIn | `https://api.linkedin.com/v2` | posts, search | partial (limited scopes) |

Each entry includes UI-pattern signatures so `swap_ui_to_api` can detect when a UI sequence maps to an API call.

---

## 41. Storage & Persistence

### Reads (read-only, via path config)
`matebackend/workflows.db`: `workflows`, `pdd_instance`, `pdd_execution_step`, `pdd_step_anchor_event`, `events`, `cross_staff_clusters`, `employees`, `mate_employees`

### Writes — all in `mutations.db` (this repo's dedicated DB)
- `workflow_mutations` — hash-chained provenance
- `mutation_weights` — Bayesian Beta posteriors
- `mutation_calibration` — isotonic curves
- `mutation_experiments` — A/B definitions + results
- `kg_nodes`, `kg_edges` — knowledge graph
- `cluster_templates` — induced templates per cluster
- `anomaly_inbox` — flagged outliers
- `evolutionary_chains` — discovered chains with fitness
- `marketplace_exports` — opt-in shared templates
- `mutation_blocklist_audit` — auto-blocklist events
- `approval_decisions` — analyst approvals/rejections
- `lineage` — workflow mutation history
- `plugin_registry` — installed 3rd-party plugins
- `performance_profile` — primitive timing data

**Pragmas:** WAL, synchronous=NORMAL, busy_timeout=300s, autocommit, foreign_keys=ON.

### Output to matebackend (via `exporters.py`)
The SDK writes mutated workflows into the **existing** matebackend schema fields that Gate 3 already reads (no new fields invented):
- `pdd_execution_step.*` — cleaned, mutated step rows
- `pdd_instance.processes_json` — updated process JSON
- `workflow_inefficiency_classifications.agent_config_json` — derived from mutated workflow
- `workflow_inefficiency_classifications.agent_tools_json` — bound tools
- `workflow_inefficiency_classifications.agent_instructions_md` — from cleaned step sequence
- `workflow_inefficiency_classifications.implementation_blueprint_llm` — reflects mutation
- `workflow_inefficiency_classifications.agentic_architecture_llm` — parallelism/sub-workflows detected
- `workflows.workflow_hash` — recomputed
- `workflows.analysis_run_id` — set to mutation_run_id

Gate 3 reads these unchanged. **No new contract.**

---

## 42. Security, Privacy, Compliance

- Workflows contain PII; SDK passes through untouched, never leaves the box
- **Zero outbound network from SDK** in production
- Provenance access tier matches `workflows`
- Per-tenant isolation at storage layer
- Hash-chain provenance for tamper-evidence (SOC2-ready)
- Marketplace: DP + k-anonymity + manual first-export review
- GDPR right-to-erasure: cascading deletion across provenance + KG + cluster memberships + outcome signals + lineage
- Plugin code signing mandatory
- Sandbox isolation for plugins
- No third-party data processors

---

## 43. Operational Hardening

### SLA matrix
| Caller-facing guarantee | Target |
|---|---|
| `mutate_workflow` returns within 60s for safe-only policy | 99.5% |
| Provenance never lost | 99.999% durability |
| Approval queue freshness ≤5min | 99% |
| Rollback succeeds for entries <90d old | 100% |
| Bulk mutation throughput ≥500 wf/hr | 99% |
| Knowledge graph point query p95 < 50ms | 99% |
| LLM cost stays $0 | 100% (guaranteed by zero LLM code) |

### Failure modes (FMEA)
| Failure mode | Detection | Effect | Mitigation |
|---|---|---|---|
| `mutations.db` locked | health probe / busy_timeout | mutations refused | circuit breaker; fall back to in-memory queue with disk overflow |
| Bad mutation deployed | smoke test on import | planner refuses to start | versioned loading; rollback to last-known-good |
| Outcome attribution bug | property-based tests | wrong mutations rewarded | quarantine weights; freeze updates until fixed |
| Approval queue starvation | queue age alarm | mutations stuck | auto-expire after 7d, escalate to standard policy |
| Tenant data leak via shared template | DP audit | data exposure | manual review of every first export per tenant |
| Plugin code injection attempt | signature verification | rejected at load | code signing + signature key rotation |
| Performance regression | budget assertion in CI | merge blocked | profiler dashboard surfaces slow primitives |
| Hash chain integrity failure | scheduled chain replay | tamper detected | immediate page; chain replay to detect break point |

### Capacity planning
- Single tenant batch: ≥500 workflows/hour on 4-core
- Multi-tenant: ≥2000 workflows/hour aggregate
- Approval queue: surface within 5min of mutation completion
- Storage growth: ~10 KB per mutation provenance row → ~3.6 GB/year at 1000 mutations/day

---

## 44. Observability & Metrics

### Structured logs (per invocation)
`workflow_id`, `mutation_name + version`, `status`, `duration_ms`, `raw_confidence`, `calibrated_confidence`, `weight`, `tier1_passed`, `tier2_passed`, `tier2_failure_reasons`, `approval_state`, `cluster_id`, `peer_consensus`, `lineage_id`, `tenant_id`.

### Metrics
- `mutations_detected_total{name}`, `mutations_applied_total{name, status}`
- `mutations_rolled_back_total{name, reason}`, `mutations_pending_approval{name}`
- `verifier_tier1_pass_rate`, `verifier_tier2_pass_rate`
- `tier2_failure_reasons_total{reason}`
- `outcome_attribution_value{mutation}`, `auto_blocklist_events_total{mutation}`
- `calibration_error{mutation}`
- `cross_staff_anomalies_total{role}`
- `evolutionary_chains_promoted_total`
- `marketplace_exports_total{tenant}`
- `kg_query_duration_ms{query_type}` (histogram)
- `mutation_apply_duration_ms{name}` (histogram)
- `provenance_chain_integrity_failures_total` (always 0)
- `approval_queue_age_seconds` (gauge)
- `plugin_loaded_total{name, version}`

### Alarms (with runbook links)
| Alarm | Trigger | Severity | Runbook |
|---|---|---|---|
| Hash-chain mismatch | any | Page | RB-001 |
| Provenance write failure | >0.1% / 5min | Page | RB-002 |
| Approval queue age | >24h oldest | Ticket | RB-003 |
| Mutation rollback rate | >10% / 24h | Investigate | RB-004 |
| Calibration ECE | >0.15 sustained | Investigate | RB-005 |
| Cross-staff anomaly burst | >50 / 1h | Ticket | RB-006 |
| KG query p95 | >500ms / 10min | Investigate | RB-007 |
| Auto-blocklist event | any | Notify | RB-008 |
| Plugin signature verification failure | any | Page | RB-009 |
| Performance budget breach | p99 > 2× budget for 1h | Investigate | RB-010 |

---

## 45. Runbook Index

Each runbook (`docs/runbooks/RB-NNN-*.md`) follows a standard template:

1. **Alarm name** + symptoms
2. **Diagnostics** — commands to run, queries to execute
3. **Remediation** — step-by-step actions
4. **Escalation** — when to page, to whom
5. **Post-mortem template** — required fields for incident retrospective

10 runbooks ship with the SDK; new ones added as new alarms are introduced.

---

## 46. Performance Budgets

| Operation | p50 | p95 | p99 |
|---|---|---|---|
| Load workflow | 100ms | 500ms | 2s |
| Plan (25-mutation catalog) | 70ms | 250ms | 900ms |
| Apply single mutation | 20ms | 80ms | 200ms |
| Verifier tier 1 + 2 | 10ms | 40ms | 150ms |
| Provenance write (hash + insert) | 8ms | 40ms | 150ms |
| Cross-staff cluster query | 50ms | 200ms | 800ms |
| KG point query | 10ms | 50ms | 200ms |
| KG traversal (3 hops) | 50ms | 200ms | 600ms |
| Calibration apply | <1ms | 2ms | 5ms |
| Template induction (per cluster) | 200ms | 1s | 3s |
| Counterfactual simulate_removal | 20ms | 100ms | 500ms |
| Visualization SVG render | 100ms | 400ms | 1s |
| Evolutionary generation (offline) | 30s | 90s | 5min |
| Bulk mutate 100 workflows (parallelism=4) | 20s | 60s | 180s |
| **End-to-end single workflow** | **100ms** | **500ms** | **2s** |

All asserted in CI via `tests/performance/`.

---

## 47. Cost Model

| Item | Cost |
|---|---|
| LLM calls | **$0** |
| Compute (one 4-core box) | server cost only |
| Storage (SQLite, mutations.db, ~3.6 GB/year) | server cost only |
| Network egress | **$0** |
| **Total marginal cost per workflow** | **$0** |

At any scale, forever. The only operating costs are the box and the human approval team for medium+ risk mutations.

---

## 48. Testing Strategy

| Layer | Approach |
|---|---|
| IR | Roundtrip + invariants (DAG, immutability) |
| Primitives | Unit tests + Hypothesis property-based |
| Each mutation | 4 fixtures: 0/1/many matches, verifier-fail |
| DSL | YAML → Mutation roundtrip; invalid YAML rejection |
| Planner | Conflict resolution, ordering, enables |
| Applier | Multi-mutation pipelines, rollback semantics |
| Verifier tier 1 | All structural invariants |
| Verifier tier 2 | Output/effect preservation under each mutation type |
| Provenance | Append-only, hash-chain integrity, rollback |
| Outcome loop | Shapley math, Bayesian update math, significance gates |
| Calibration | Isotonic fit on synthetic data; ECE bounds |
| Cross-staff | Cluster stability, template LCS correctness |
| Knowledge graph | Query correctness, incremental updates |
| Evolutionary | Fitness monotonicity, valid offspring only |
| Marketplace | DP ε bound, k-anonymity guarantee |
| Plugins | Signature verification, sandbox enforcement |
| Lineage | Tree consistency, rollback correctness |
| Visualization | SVG validity, diff correctness |
| Counterfactual | Essentiality score monotonicity |
| End-to-end | Real workflow → mutated → expected diff |
| Regression | Snapshot tests per release on curated corpus |
| Performance | p50/p95/p99 under load assertion |
| Adversarial | Synthetic workflows designed to confuse each mutation |
| Chaos | Drop provenance writes, corrupt registry, partition tenant |
| LLM-import check | CI fails if any code imports an LLM client |

---

## 49. Test Corpus

Two categories under `tests/fixtures/`:

### Synthetic corpus (~30 workflows)
Hand-authored to exercise each mutation. Every mutation has at least one positive fixture (should match) and one negative (must not match).

### Real-anonymized corpus (~20 workflows from ChipChip data)
Anonymized snapshots of actual workflows from the benchmark CSV. PII stripped (names → `EMP-0001`, document titles → generic). Used for regression: any mutation behavior change visible here triggers review.

Categories represented:
- Finance (payroll, tax, reconciliation) ×7
- Marketing/Comms (campaigns, vendor proposals) ×4
- Engineering (API testing, code maintenance) ×3
- Operations (logistics, monitoring) ×3
- HR (recruiting, KPI reviews) ×3

---

## 50. Versioning & Compatibility

- SDK semver: major bump for IR / provenance breaking changes
- Each mutation independently semver-versioned
- Provenance records version applied → replay reproducible
- IR schema versioned; backward-compatible loaders
- Taxonomies version-controlled (PR review required)
- Policies versioned; rollback supported
- Plugins respect SDK's minimum-required-version

### Deprecation policy
A mutation marked `deprecated` continues to load for 90 days, refuses new detections, then is removed in the next major release.

---

## 51. Migration & Integration Plan

### Read path
- `workflow_mutation.loader` reads from `matebackend/workflows.db` via a configurable path
- Read-only access only (`PRAGMA query_only=ON`)
- No modifications to `matebackend` source

### Write path
- All SDK state in dedicated `mutations.db`
- Output to matebackend via `exporters.write_mutated_to_matebackend(workflow, target_db_path)`
- Writes ONLY to existing fields (see Section 41)
- Optional dry-run: produce mutated workflow without writing back

### Integration with Gate 3
- No changes to Gate 3 code
- Gate 3 reads `pdd_execution_step`, `workflow_inefficiency_classifications.*_json` as it always has
- Mutated rows are indistinguishable in shape from unmutated rows
- Differentiator: `analysis_run_id` points to a mutation_run_id when set

### Integration with benchmark
- `matebackend/benchmark/core/pipeline_worker.py` can optionally invoke `workflow_mutation.mutate_workflow(...)` between Gate 1b and Gate 2
- Controlled by env var `BENCHMARK_ENABLE_MUTATION_PRE_GATE2`
- When enabled, Gate 2 sees mutated workflows → expected ROI lift documented in Section 1.4

### Rollout sequence
1. Build SDK in new repo (Phases 1–5)
2. Install in `matebackend` virtualenv as a sibling package (`uv add ../workflow_mutation`)
3. Run mutation on 10 pilot workflows; compare Gate 2 results before/after
4. Expand to all 98 benchmark workflows
5. Enable mutation pre-Gate-2 by default for the benchmark
6. Enable mutation pre-Gate-2 in production extraction (with `safe_only` policy first)

---

## 52. Risks & Mitigations

| Risk | Severity | Mitigation |
|---|---|---|
| Deterministic detection misses a real opportunity | Low | Add primitives or taxonomies; iterate based on missed cases in approval queue |
| Mutation removes load-bearing step | High | Tier 1: prerequisites; tier 2: outputs/effects; counterfactual primitive flags high-essentiality |
| Taxonomy authored incorrectly | Medium | PR review + tests on every taxonomy change |
| Cross-staff cluster instability | Medium | Cluster IDs persisted; re-cluster only on drift detection |
| KG inconsistency under concurrent updates | Medium | Single-writer with WAL; periodic reconciliation job |
| Calibration data sparse for new mutations | Low | Default to raw confidence until N samples; widen CI |
| Evolutionary degenerate chains | Medium | Verifier as fitness gate; risk gating preserved |
| Marketplace data leak | High | DP + k-anonymity + manual review; opt-in only |
| Hash chain integrity failure | High | Immediate page; replay to detect break point |
| Operator runs aggressive policy by accident | High | Default `safe_only`; explicit opt-in for aggressive |
| Bayesian weights drift | Medium | Significance gates + A/B framework + nightly drift alarm |
| Provenance unbounded growth | Low | Time-partitioning + cold-storage after 90 days |
| Plugin escape attempt | High | Code signing + sandbox + CI gate on plugin imports |
| Performance regression | Medium | CI budget assertions; profiler dashboard |
| Gate 3 schema drift | Medium | Integration test runs in CI against current matebackend schema |

No LLM-related risks — there's no LLM.

---

## 53. Phased Rollout

### Phase 1 — Foundation (2 weeks)
IR + Loader + Mutation Protocol + Registry + 8 core primitives + 5 safe pruners + Verifier tier 1 + 2 + Provenance (append-only, hash-chained) + CLI single-workflow mutation. **Usable SDK.**

### Phase 2 — Compressors + Approval (2 weeks)
4 compressors + Human approval queue + Dashboard diff viewer + Basic metrics + Lineage tracker. **Production-ready for safe + low policies.**

### Phase 3 — Enrichers + Calibration + Outcome Loop (3 weeks)
4 enrichers + Taxonomy files + Empirical calibration + Bayesian outcome loop + Statistical significance gates.

### Phase 4 — Cross-Staff Layer (3 weeks)
Read `cross_staff_clusters` + Template induction + Anomaly detection + 4 cross-staff mutations + Peer consensus scoring + Active learning approval loop.

### Phase 5 — Knowledge Graph + Transformers + DSL (3 weeks)
Knowledge graph schema + queries + `swap_ui_to_api` for ChipChip top tools (QuickBooks, Telegram, Gmail) + Mutation DSL + Visualization.

### Phase 6 — Restructurers + A/B + Multi-tenancy (3 weeks)
4 restructurers + A/B testing framework + Per-tenant isolation + Cross-workflow template mining.

### Phase 7 — Evolutionary + Marketplace + Plugins (4 weeks)
Evolutionary search + Cross-tenant marketplace (opt-in) + Plugin system + DP audit pipeline.

### Phase 8 — Hardening (ongoing)
Performance optimization + Chaos testing + Audit log export tooling + Compliance certifications.

**Total to production-grade: ~5 months. Phase 1 + 2 ship something usable in 4 weeks.**

---

## 54. Success Criteria

1. **≥80% of production workflows have at least one safe mutation applied automatically**
2. Mutation provenance is the source of truth for "why did this workflow change"
3. **Adding a new mutation takes one developer < a day** including tests
4. Downstream Gate 3 agent quality measurably improves
5. Analyst approval queue processed end-of-day under standard policy
6. **LLM spend = $0 always**
7. **No outbound network calls from SDK in production**
8. **Median per-workflow processing time ≤100ms**
9. Cross-staff anomaly inbox surfaces ≥1 actionable insight per role per week
10. Calibration ECE per mutation < 0.1 after 100 samples
11. ≥1 evolutionary chain promoted to catalog within 6 months
12. ≥1 A/B experiment proves a new mutation's value in first 6 months
13. Provenance chain integrity verifies cleanly across all production data
14. SDK runs successfully in a fully offline environment for testing/dev
15. **Gate 2 `yes`-with-ROI rate moves from 3% → ≥40%** (the headline metric from Section 1)
16. ROI variance across models for same workflow drops from 100× to ≤2×
17. ≥1 ChipChip 3rd-party plugin authored and merged within first year
18. Performance budget assertions passing in CI on every PR

---

## 55. Onboarding Guide — New Engineer, First Week

### Day 1 — Setup + Tour
- Clone repo
- `make install` → uv sets up venv with all deps
- `make test` → 60 seconds, all green
- Read `docs/README.md` + this SDD's executive summary
- Run CLI: `python -m workflow_mutation mutate <fixture_id> --policy safe_only --dry-run`
- Read 3 existing mutation files (`library/pruners/remove_idle_gap.py` + …)

### Day 2 — Write Your First Fixture
- Pick a real anonymized workflow from `tests/fixtures/real/`
- Author a synthetic workflow that exercises a specific pattern you want to handle
- Save under `tests/fixtures/synthetic/`
- Verify it loads via `loader.load(fixture_path)`

### Day 3 — Design Detection
- Write the detection algorithm on paper (or whiteboard)
- Identify which primitives you'll compose
- Sketch the structural pre-condition + the value scoring
- Get feedback from a senior engineer

### Day 4 — Implement
- `make new-mutation NAME=my_mutation --template pruner` → scaffolds the file
- Implement `detect()` using primitives
- Implement `apply()` (deterministic, no LLM)
- Implement `verify()` (cheap heuristics)
- Run `pytest tests/library/test_my_mutation.py`

### Day 5 — Tests + PR
- Author the 4 mandatory test cases (0 matches, 1 match, many matches, verifier-fail)
- Run `make ship` → lint, type, test, regression, perf
- Open PR with rationale, sample matches, fixture link, expected production impact
- Code review checklist auto-applied

### Outcome
First mutation merged + deployed by end of week 1. Subsequent mutations should take < 1 day each.

---

## 56. Business Outcome Metrics

Beyond engineering metrics, track:

| Metric | Target Year 1 |
|---|---|
| Workflows automated (live agents) | 50+ |
| $/yr saved across automated workflows | ≥$25,000 |
| Avg minutes saved per workflow per run | 5–10 min |
| Agent build success rate uplift vs no-mutation baseline | +30 percentage points |
| Operator hours invested in approval queue | <2 hr/week per analyst |
| Operator hours saved by automation (downstream of mutation) | >100 hr/quarter |
| ROI on SDK dev investment | breakeven within 6 months |
| Customer NPS impact (if visible) | +5 points |

These metrics live in the dashboard and are reported monthly.

---

## 57. Audit & Compliance Export

`audit_export.py` produces compliance-ready reports:

### Formats
- **CSV** — flat table of all provenance entries for a workflow_id or date range
- **JSON** — full structured export with hash chain
- **PDF** — formatted report with diff visualizations, signatures, audit trail

### Use cases
- SOC2 evidence collection
- GDPR data subject access requests
- Internal audit reviews
- Customer compliance requests

### Fields included
- Every mutation applied/rolled back/rejected
- Approval decisions with reviewer
- Hash chain segment verification status
- Numeric evidence for each detection
- Diff before/after
- Outcome attribution if available

---

## 58. Architecture Decision Records (ADR Index)

Decisions captured in `docs/adr/`:

- ADR-001: Why no LLM, ever
- ADR-002: DAG vs linear step list
- ADR-003: Hash-chain provenance
- ADR-004: Two-tier verifier (no LLM judge)
- ADR-005: Bayesian Beta posteriors for outcome loop
- ADR-006: Shapley attribution for mutation chains
- ADR-007: Mutation per-mutation semver
- ADR-008: `safe_only` as default policy
- ADR-009: SQLite for all state (not a separate graph DB)
- ADR-010: Separate repo (not under matebackend)
- ADR-011: Plugin code signing requirement
- ADR-012: DSL for mutation authoring (alongside Python)
- ADR-013: Statistical significance gates on weight updates
- ADR-014: Hexagonal / Clean Architecture — `domain` is pure, `application` orchestrates via `ports`, `infrastructure` implements ports, `interfaces` drives use cases; `composition_root.py` is the only wiring point. Rationale: testability without I/O, replaceable infra, domain purity, easy plugin extension. Consequences: small upfront indirection cost (port interfaces) vs. long-term maintainability. Alternatives considered: flat package layout (rejected — couples domain to SQLite), service-per-file layered architecture (rejected — less explicit dependency rule).
- ADR-015: Tactical DDD building blocks — explicit `entities/`, `value_objects/`, `aggregates/`, `events/`, `services/`, `specifications/`, `factories/`, `protocols/`, `exceptions/` subpackages inside `domain/`. Rationale: each pattern has a different lifetime and constraint set; co-locating them in one file blurs the dependency rule. Consequences: more files, but each file is tiny and intention-revealing.
- ADR-016: Typed IDs over raw strings — `WorkflowId`, `StepId`, `MutationRunId`, `RowHash` as distinct value objects (Pydantic `RootModel[str]` with validators). Rationale: prevents passing the wrong ID type; makes APIs self-documenting; mypy enforces. Consequences: trivial wrapping overhead; small ergonomic cost at API boundaries (resolved by factory helpers).
- ADR-017: CQRS-lite — write paths use Command objects, read paths use Query objects; use cases have a 1:1 mapping. Rationale: explicit input shapes, simpler audit logging, clearer use-case signatures. Consequences: more files, but each file is small and clearly labeled.
- ADR-018: Domain Events + Outbox pattern — every state-changing use case emits a domain event; an `EventBus` port dispatches; the SQLite outbox guarantees at-least-once delivery. Rationale: decouples cross-cutting concerns (metrics, alarms, calibration triggers) from use cases; supports future async event consumers. Consequences: event schema needs versioning; we accept this trade for the looser coupling.
- ADR-019: Unit of Work — `UnitOfWork` context manager wraps multi-repository writes in one transaction. Rationale: provenance, weights, and KG updates must commit atomically for any single mutation pass. Consequences: repositories must support participating in a UoW (concrete repos register on the UoW's connection).
- ADR-020: Specifications over inline `if`s — business rules become reusable, testable `Specification` objects with `is_satisfied_by(...)` + composability. Rationale: clarity, test isolation, reuse across mutations. Consequences: more classes; weakly mitigated by small Specification base.

Each ADR: context, decision, alternatives considered, consequences, who approved.

---

## 59. Open Questions

1. `mutations.db` co-locate with `benchmark_archive.db` or fully separate?
2. How does mutation interact with workflow versioning when extraction re-runs same day?
3. Taxonomy hot-reload vs restart?
4. Mutation outcomes feed back into extraction (closed loop on extractor)?
5. Knowledge graph: SQLite vs dedicated graph DB at scale?
6. Marketplace governance: who approves a new tenant's opt-in?
7. Evolutionary search cadence: nightly, weekly, on-demand?
8. Plugin signing key rotation policy?

---

## 60. Document History

| Version | Date | Author | Change |
|---|---|---|---|
| 1.0 | 2026-06-03 | Misganaw | Initial draft |
| 2.0 | 2026-06-03 | Misganaw | Advanced: 4-tier verifier, narrator, evolution with LLM fitness, synthesizers |
| 3.0 | 2026-06-03 | Misganaw | Lean / deterministic-first; single LLM call ceiling; 17 mutations |
| 3.1 | 2026-06-03 | Misganaw | Lean core + advanced (cross-staff, KG, evolution, marketplace); ≤1 LLM call/workflow |
| 3.2 | 2026-06-03 | Misganaw | Pure deterministic; LLMVerifier removed entirely; tier-2 strengthened |
| 4.0 | 2026-06-03 | Misganaw | **Production-hardened, ChipChip-anchored.** Real-world problem statement + 7 anchored workflows + repo layout + onboarding + ChipChip tool registry + DSL + plugins + lineage + visualization + counterfactual + significance gates + performance profiler + audit export + ADR index + 13 enhancements over v3.2. Same pure-deterministic design center. |
| 5.0 | 2026-06-03 | Misganaw | **Hexagonal / Clean Architecture.** Repo restructured into `domain/` (pure), `application/` (use cases) + `application/ports/` (interfaces), `infrastructure/` (adapters), `interfaces/` (CLI / HTTP), with `composition_root.py` wiring. Dependency rule enforced. Tests mirror layers. ADR-014 added. Same pure-deterministic design center. |
| 6.0 | 2026-06-03 | Misganaw | **Hexagonal + Domain-Driven Design tactical patterns.** Domain layer expanded into explicit `entities/`, `value_objects/`, `aggregates/`, `events/`, `services/`, `specifications/`, `factories/`, `protocols/`, `exceptions/`. Application layer adds `commands/`, `queries/`, `handlers/`, `dtos/`, `services/` (UoW). Ports split into `repositories/`, `gateways/`, `infrastructure/`. Infrastructure split into `persistence/sqlite/`, `persistence/yaml/`, `persistence/memory/`, `messaging/`, `gateways/`, `system/`, `observability/`, `security/`. Interfaces add `cli/commands/` + `cli/presenters/`. Full event catalog (Section 9.8). Typed IDs (`WorkflowId`, `StepId`, …). CQRS-lite. UoW. ADRs 015–020 added. Same pure-deterministic design center. |

---

## 61. v3.2 → v4.0 Changes Summary

| Section | v3.2 | v4.0 |
|---|---|---|
| Real-world anchor | abstract | **7 ChipChip workflows from pivot CSV** |
| Problem statement | not present | **Section 1: measured 3% → 40% target** |
| Repo layout | not specified | **Section 9: full directory + tooling + CI** |
| Mutation catalog | 23 | **25** (added `remove_observation_only`, `remove_aborted_subworkflow`) |
| Primitives library | ~40 | **~50** (added counterfactual + preservation) |
| Mutation authoring | Python only | **Python + DSL (YAML)** |
| Plugin system | not present | **Code-signed 3rd-party plugins** |
| Lineage | implicit | **First-class tracker (Section 27)** |
| Visualization | not present | **Section 29: graphviz / SVG / Mermaid / diff** |
| Counterfactual | mentioned | **First-class primitive + verifier integration** |
| Significance gates | mentioned | **Formal CI-bounded outcome promotion** |
| Performance profiler | not present | **Built-in, per-primitive instrumentation** |
| ChipChip tool registry | generic | **Concrete production endpoints (Section 40)** |
| Public API contracts | partial | **Strict pre/post/error tables per function (Section 37)** |
| SLA + FMEA | mentioned | **Production-ready matrix + 15-entry failure modes** |
| Onboarding | mentioned | **Day-by-day week-1 path (Section 55)** |
| Business metrics | implicit | **Section 56: $/yr, hours saved, NPS** |
| Audit export | not present | **CSV / JSON / PDF compliance reports** |
| ADR index | not present | **13 decision records cataloged** |
| Migration plan | brief | **Section 51: full integration with matebackend + benchmark** |
| Test corpus | mentioned | **30 synthetic + 20 anonymized real workflows** |
| LLM | $0 (still optional in v3.1) | **$0 — no LLM imports allowed, CI-enforced** |
| Total sections | 39 | **61** |

v4.0 is the **production-grade, ChipChip-specific, deterministic mutation SDK** ready for repo bootstrap.

---

## End of Document

Next step: green-light v4.0 → initialize the new `workflow_mutation/` repo using Section 9's directory structure + commit this SDD as `docs/SDD.md` + start Phase 1.
