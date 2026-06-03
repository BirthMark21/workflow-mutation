# workflow_mutation

Deterministic Python SDK that converts noisy extracted workflows into clean,
automatable workflow specifications. **Zero LLM calls. Fully offline.**

## What this does

Reads a noisy extracted workflow from `matebackend/workflows.db`, applies named
deterministic transformations (mutations) — pruning interruptions, merging
loops, inferring triggers, swapping UI sequences for API calls — and writes the
cleaned workflow back into the same production schema fields the agent builder
already reads.

The agent layer (Gate 3) is unchanged. It just receives cleaner input.

## Install

```bash
# From the repo root
pip install -e ".[dev]"

# Or via make
make install
```

The SDK is a normal Python package (Python ≥ 3.10). Import it like any other:

```python
from workflow_mutation import (
    WorkflowMutationApp,
    build_for_runtime,
    build_for_tests,
    SAFE_ONLY,
    STANDARD,
    AGGRESSIVE,
    autodiscover,
)
```

## CLI usage

```bash
# Dry-run (plans + reports, never persists)
python -m workflow_mutation mutate <workflow_id> --policy safe_only --dry-run

# Apply safe-only (auto-applied; no human gate)
python -m workflow_mutation mutate <workflow_id> --policy safe_only

# List pending approval requests (medium-risk and above)
python -m workflow_mutation list-pending

# Walk and verify the hash-chained provenance log
python -m workflow_mutation verify-chain

# Just plan; don't apply
python -m workflow_mutation plan <workflow_id> --policy standard
```

## Library usage

The same `WorkflowMutationApp` you use from the CLI is the only entry point
you need from Python:

```python
from pathlib import Path
from workflow_mutation import (
    autodiscover,
    build_for_runtime,
    SAFE_ONLY,
)
from workflow_mutation.application.commands.mutate_workflow_command import (
    MutateWorkflowCommand,
)

# 1. Register all built-in mutations
autodiscover()

# 2. Wire ports → adapters (composition root)
app = build_for_runtime(
    matebackend_workflows_db_path=Path("../matebackend/workflows.db"),
    mutations_db_path=Path("./mutations.db"),
)

# 3. Run a use case
result = app.mutate_workflow.execute(
    MutateWorkflowCommand(
        workflow_id="wf-2026-06-03-abc",
        policy_name="safe_only",
        dry_run=False,
    )
)

print(f"mutation_run_id: {result.mutation_run_id}")
for item in result.apply_report.items:
    print(f"  {item.mutation_name}: {item.status}  ({item.rationale})")
```

### Embedding in tests

```python
from workflow_mutation import build_for_tests
from workflow_mutation.infrastructure.persistence.memory.workflow_repository import (
    InMemoryWorkflowRepository,
)

repo = InMemoryWorkflowRepository()
repo.add(my_workflow)
app = build_for_tests(workflow_repo=repo)
```

### Writing your own mutation

```python
from workflow_mutation.registry import register
from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.verification_result import VerificationResult


@register("drop_zero_duration_steps")
class DropZeroDurationSteps:
    version = "1.0.0"
    risk = "safe"
    requires_approval = False
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        ids = [s.id for s in w.steps if (s.duration_observed_ms or 0) == 0]
        if not ids:
            return []
        return [Match(
            mutation_name=self.name,
            site={"step_ids": ids},
            confidence=0.99,
            rationale=f"{len(ids)} step(s) with 0 duration",
            estimated_value=0.0,
        )]

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        ...   # build the diff + new Workflow

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        ...
```

The `@register` decorator validates the protocol shape at import time. Add the
file under `workflow_mutation/library/<category>/` and `autodiscover()` picks
it up.

## Design center

Six guarantees:

1. **Zero LLM calls** — anywhere, ever ([ADR-0001](docs/adr/0001-no-llm.md))
2. **Zero outbound network calls** — fully offline-capable
3. **Deterministic** — same input → same output, every time
4. **Hexagonal / Clean Architecture** — domain knows nothing of SQLite, Click,
   or the file system ([ADR-0002](docs/adr/0002-hexagonal-architecture.md))
5. **DDD tactical patterns** — entities, value objects, events, specifications,
   protocols, exceptions ([ADR-0003](docs/adr/0003-ddd-building-blocks.md))
6. **Hash-chained provenance** — tamper-evident audit trail
   ([ADR-0004](docs/adr/0004-hash-chained-provenance.md))

See [docs/SDD.md](docs/SDD.md) for the full Software Definition Document.

## Repo layout

```
workflow_mutation/
├── workflow_mutation/
│   ├── __init__.py                ← Public facade
│   ├── composition_root.py        ← build_for_runtime / build_for_tests
│   ├── registry.py                ← @register + autodiscover
│   ├── domain/                    ← Pure domain (no I/O)
│   │   ├── entities/              ← Workflow aggregate root
│   │   ├── value_objects/         ← Step, Edge, Policy, IDs …
│   │   ├── events/                ← MutationApplied, ApprovalRequested …
│   │   ├── services/              ← WorkflowVerifier
│   │   ├── specifications/        ← OutputPreserved, EffectPreserved …
│   │   ├── protocols/             ← Mutation Protocol
│   │   └── exceptions/            ← WorkflowNotFound, PolicyViolation …
│   ├── application/               ← Use cases + ports
│   │   ├── commands/              ← PlanMutationsCommand, MutateWorkflowCommand
│   │   ├── dtos/                  ← PlanDTO, ApplyReportDTO, MutateResultDTO
│   │   ├── use_cases/             ← PlanMutations, MutateWorkflow
│   │   ├── ports/
│   │   │   ├── repositories/      ← WorkflowRepository, ProvenanceRepository
│   │   │   ├── gateways/          ← ApprovalGateway
│   │   │   └── infrastructure/    ← Clock, IdGenerator, EventBus
│   │   └── services/              ← UnitOfWork
│   ├── infrastructure/            ← Adapters (concrete I/O)
│   │   ├── persistence/sqlite/    ← SqliteWorkflowRepository, SqliteProvenanceRepository
│   │   ├── persistence/memory/    ← In-memory test doubles
│   │   ├── messaging/             ← InMemoryEventBus
│   │   ├── observability/         ← structlog (optional)
│   │   ├── gateways/              ← CliApprovalGateway, MatebackendExporter
│   │   └── system/                ← SystemClock, SystemIdGenerator
│   ├── interfaces/                ← Inbound adapters
│   │   └── cli/                   ← Click CLI
│   ├── library/                   ← The mutations themselves
│   │   ├── pruners/               ← remove_idle_gap, remove_dead_end_click …
│   │   └── compressors/           ← merge_repeated_loop, merge_adjacent_typing
│   └── primitives/                ← Reusable algorithms (graph, sequence, …)
├── tests/                         ← domain / application / infrastructure / library
├── docs/                          ← SDD + ADRs
├── pyproject.toml                 ← Package metadata + extras
├── Makefile                       ← install / test / lint / type / ship
└── .github/workflows/ci.yml       ← Lint + type + tests + zero-LLM gate
```

## Status

Phase 1 (foundation, complete):
- IR (Workflow aggregate, Step, Edge), all immutable
- Mutation protocol + registry + 7 mutations (5 pruners, 2 compressors)
- Tier 1 (structural) + Tier 2 (semantic) verifier
- SQLite repositories (read-only workflows, hash-chained mutations)
- In-memory adapters for tests
- Composable specifications + domain events + in-memory event bus
- CLI + library entrypoints
- Test suite (domain, application, infrastructure, library)

See [docs/SDD.md](docs/SDD.md) for the full rollout plan.
