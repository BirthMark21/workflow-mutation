"""workflow_mutation — deterministic Python SDK for mutating extracted workflows.

Zero LLM calls. Fully offline. Same input -> same output, always.

Hexagonal + DDD architecture:
- domain/        — pure entities, value objects, aggregates, events, services, ...
- application/   — use cases, commands, queries, dtos, ports
- infrastructure/ — concrete adapters (sqlite, system, memory)
- interfaces/    — inbound adapters (CLI, HTTP)
- library/       — mutations
- primitives/    — reusable deterministic algorithms

See docs/SDD.md for the full design document.
"""

__version__ = "0.1.0"

# Re-export the most-used public types for convenience
from workflow_mutation.composition_root import (
    WorkflowMutationApp,
    build_for_runtime,
    build_for_tests,
)
from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.policy import (
    AGGRESSIVE,
    AUDIT_ONLY,
    SAFE_ONLY,
    STANDARD,
    Policy,
    get_policy,
)
from workflow_mutation.facade import BulkReport, WorkflowResult, mutate_all
from workflow_mutation.registry import all_mutations, autodiscover, get, register

__all__ = [
    "__version__",
    "Workflow",
    "Policy",
    "SAFE_ONLY",
    "STANDARD",
    "AGGRESSIVE",
    "AUDIT_ONLY",
    "get_policy",
    "register",
    "get",
    "all_mutations",
    "autodiscover",
    "WorkflowMutationApp",
    "build_for_runtime",
    "build_for_tests",
    "mutate_all",
    "BulkReport",
    "WorkflowResult",
]
