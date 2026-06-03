# Claude Code instructions for `workflow_mutation/`

## Hard rules
- **No LLM imports.** Ever. Not `openai`, not `anthropic`, not `google.generativeai`,
  not `langchain`, not local model libraries. CI fails on any LLM import.
- **No outbound network calls** in production code paths.
- **Read-only** against `../matebackend/workflows.db`. Use `PRAGMA query_only=ON`
  on every connection.
- **Writes only** to this repo's `mutations.db`.
- Mutation `apply()` must be deterministic (no LLM, no randomness, no clock-based
  branching). Same input → same output.

## Where things live
- Mutations: `workflow_mutation/library/<category>/<name>.py`
- Primitives: `workflow_mutation/primitives/`
- Taxonomies: `workflow_mutation/taxonomies/*.yaml`
- Tests: `tests/` mirroring package structure
- ADRs: `docs/adr/`
- Runbooks: `docs/runbooks/`

## Adding a new mutation (the standard workflow)
1. Pick category (pruner / compressor / enricher / transformer / restructurer / cross_staff)
2. Create `workflow_mutation/library/<category>/<name>.py`
3. Implement `detect()`, `apply()`, `verify()` as a class registered via `@register("<name>")`
4. `detect()` composes primitives — no LLM
5. `apply()` is a pure function returning a `MutationResult`
6. `verify()` runs cheap structural + semantic checks
7. Add 4 test cases under `tests/library/<category>/test_<name>.py`:
   - zero matches case
   - one-match case
   - many-matches case
   - verifier-fail case

## What "deterministic" requires
- No `random.random()`, `time.time()`, `uuid.uuid4()` unless seeded
- No reading from `WORKFLOW_DB_PATH` without `query_only=ON`
- All mutation IDs derived from a deterministic hash of inputs

## Tests must pass before merge
- `make lint` (ruff)
- `make type` (mypy --strict)
- `make test` (unit + integration)
- `make regression` (snapshot tests on real workflow corpus)

## Coupling with matebackend
- Read from `../matebackend/workflows.db` (path configurable)
- Write back into existing schema fields (`pdd_execution_step`, `workflow_inefficiency_classifications.*_json`, etc.)
- Never invent new tables in matebackend's DB
- Our state lives in our own `mutations.db`
