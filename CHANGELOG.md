# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] — 2026-06-03

### Added — Phase 1 / 2 foundation
- Hexagonal / Clean Architecture skeleton: `domain/`, `application/`,
  `infrastructure/`, `interfaces/`.
- DDD building blocks: entities (Workflow, MutationRun, ApprovalRequest,
  Lineage), value objects (Step, Edge, Policy, IDs…), aggregates, events,
  services, specifications, factories, protocols, exceptions.
- Application layer: 7 commands, 6 queries, 9 use cases, 5 handlers,
  DTOs, ports for repositories / gateways / clock / id-gen / event bus,
  UnitOfWork + TransactionManager + ErrorTranslator.
- Infrastructure adapters: SQLite repos (workflow, provenance, weights,
  calibration, cluster, knowledge graph), YAML taxonomy, in-memory
  doubles, in-memory + persistent (outbox) event bus, CLI + queue
  approval gateways, system clock + id gen + env config,
  observability (metrics + tracer), plugin signature verifier.
- Mutation library: 7 pruners + 2 compressors + 4 enrichers +
  2 transformers + 3 restructurers + 4 cross-staff specials.
- Primitives: graph, sequence, statistical, preservation, clustering,
  information, lookup, kg_queries, calibration_ops, counterfactual.
- Shared kernel: typed IDs, timestamps, `Result[T, E]`.
- 7 YAML taxonomies (destructive, form_fill, api_swap_registry,
  trigger_action, tool_capabilities, role_priors, industry_templates).
- DSL compiler (Phase 1 subset).
- Visualization: DOT, Mermaid, text.
- CLI subcommands: mutate / plan / verify-chain / list-pending /
  rollback / lineage / get-provenance / export-audit / visualize /
  ingest-outcome / analyze-cross-staff / mine-templates.
- 18 ADRs.
- 5 runbooks (RB-001 .. RB-009).
- `docs/SDD.md` v6.0, `docs/CONTRIBUTING.md`, `docs/ONBOARDING.md`.
- CI workflow (lint + type + tests + zero-LLM grep gate).
- Pre-commit hooks.
