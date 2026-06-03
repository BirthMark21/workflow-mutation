# ADR-0001: Zero LLM Calls Inside the SDK

- **Status**: Accepted
- **Date**: 2026-06-03

## Context

Workflow mutation needs to convert noisy extracted workflows into clean
automatable specs. The obvious option is to "let an LLM rewrite it" — fast to
prototype, slow to trust. The user (ChipChip / Robroi) explicitly asked for an
SDK *free from LLM calls*.

## Decision

The `workflow_mutation` SDK is **deterministic by construction**. Every
mutation, primitive, verifier, repository, gateway, and CLI command inside
this package MUST NOT import an LLM client. The CI gate (`.github/workflows/ci.yml`)
grep-fails the build if it sees any of:

```
from (openai|anthropic|google.generativeai|cohere|litellm|langchain|llama_index|transformers)
import (openai|anthropic|cohere|litellm|langchain|llama_index|transformers)
```

LLM use is permitted **outside** this package — e.g., the benchmark may use an
LLM to score the mutated workflow. But the SDK itself is pure.

## Consequences

- (+) Every mutation is auditable: same input → same output, no temperature,
      no randomness, no network call, no billing surprises.
- (+) Hash-chained provenance is meaningful — the chain pins down exactly
      what was applied.
- (+) Fast: a full mutation pass over thousands of workflows is CPU-bound.
- (–) Detection logic must be written by hand; we cannot lean on an LLM's
      pattern-recognition. Compensated by the [[primitives]] layer.
- (–) "Common-sense" judgements (e.g., "this looks intentional") fall to the
      human approval gateway, not the SDK.

## How to apply

When adding a mutation: code the detection rule. If the rule would need
"intuition," it belongs behind `requires_approval=True`, not behind an LLM
import. See [[entities-workflow]] for what's observable per step.
