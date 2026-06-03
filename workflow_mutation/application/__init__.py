"""Application layer — use cases that orchestrate the domain via ports.

Use cases depend on:
- domain (entities, value objects, services, specifications)
- application.ports (Protocol interfaces)

Use cases do NOT depend on infrastructure or interfaces. The composition root
wires real adapters into use case constructors.
"""
