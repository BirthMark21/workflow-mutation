# Onboarding — workflow_mutation

You've just been added to the workflow_mutation SDK. Here's the path through
Week 1 (SDD Section 55).

## Day 1 — Setup + Tour
- Clone the repo.
- `pip install -e ".[dev]"` (`make install`).
- `make test` — should be green in <2s.
- Read `docs/README.md` and `docs/SDD.md` Sections 0–10.
- Run the CLI:
  ```bash
  python -m workflow_mutation mutate <fixture_id> --policy safe_only --dry-run
  ```
- Read three existing mutations:
  - `library/pruners/remove_idle_gap.py`
  - `library/compressors/merge_repeated_loop.py`
  - `library/enrichers/infer_trigger.py`

## Day 2 — Write Your First Fixture
- Pick a real anonymized workflow (or invent one).
- Save it under `tests/fixtures/synthetic/` as a Python module that builds
  a `Workflow` via `WorkflowFactory.from_pdd_rows(...)`.

## Day 3 — Design Detection
- Whiteboard the algorithm.
- Identify which primitives compose into it.
- Sketch the value-scoring (confidence × estimated_value).

## Day 4 — Implement
- Add a file under the right library subfolder.
- Implement `detect / apply / verify`.
- Register: `@register("your_mutation_name")`.
- Run `pytest tests/library -k your_mutation`.

## Day 5 — Tests + PR
- Author the 4 mandatory test scenarios (0 matches, 1 match, many, verifier-fail).
- `make ship`.
- Open the PR. Reviewer checks ADR compliance + the catalog table.

## Outcome
First mutation merged + deployed by end of week 1.
