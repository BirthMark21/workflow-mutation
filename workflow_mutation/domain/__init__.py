"""Domain layer — pure business types and rules.

This package has NO external dependencies beyond stdlib + pydantic.
No SQLite. No clock. No file I/O. No env vars. No LLM.

DDD building blocks live in subpackages:
- entities/       — identity + lifetime (Workflow, MutationRun, …)
- value_objects/  — immutable, no identity (Step, Edge, IDs, …)
- aggregates/     — consistency boundaries
- events/         — domain events (facts that happened)
- services/       — domain operations not belonging to any entity
- specifications/ — encapsulated business rules
- factories/      — complex aggregate construction
- protocols/      — type contracts (Mutation Protocol)
- exceptions/     — domain-specific errors

The dependency rule: outer layers depend on this; this depends on nothing.
"""
