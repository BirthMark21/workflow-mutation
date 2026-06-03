# Contributing to workflow_mutation

## Hard rules
1. **No LLM imports inside `workflow_mutation/`.** Period. CI fails the
   build on any `from (openai|anthropic|google.generativeai|cohere|litellm|
   langchain|llama_index|transformers)` line.
2. **The domain layer (`domain/`) has no I/O.** No SQLite, no Click, no
   file system, no clock. Add a port if you need outside data.
3. **Tests run in < 60s.** Heavy fixtures go behind explicit `-m slow`.

## Workflow
1. Branch off `main`.
2. `make install` then `make test` — should be green.
3. Author the change. Follow ADR-0002 (Hexagonal) + ADR-0003 (DDD blocks).
4. Add at least one test that fails without your change.
5. `make ship` — lint + type + tests + zero-LLM gate.
6. Open a PR. CI replays the full `make ship`. Reviewer checks ADR
   compliance + the 4 mandatory mutation test scenarios (see Section 48
   of the SDD).

## Adding a new mutation
1. Pick the right category folder under `workflow_mutation/library/`.
2. Implement `detect`, `apply`, `verify` per the `Mutation` Protocol.
3. Register: `@register("your_name")` at top of class.
4. Write tests (4 mandatory scenarios in `tests/library/.../test_*.py`).
5. Update the mutation catalog table in `docs/SDD.md` Section 15 if
   adding to that count.

## Code style
- Ruff (`make lint`) is the formatter + linter.
- mypy strict where it doesn't fight Pydantic.
- Type-annotate public APIs; type-annotate private code where it helps.
- No emojis in code or docs unless the user explicitly asks.

## Reporting bugs
File an issue with: minimal repro, expected vs actual, SDK version,
Python version, OS.
