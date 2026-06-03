# ADR-0011: Plugin code signing is mandatory

- **Status**: Accepted
- **Date**: 2026-06-03

## Context

Third-party mutations distributed as Python packages run inside our process.
A malicious or buggy plugin can leak data, crash the registry, or introduce
LLM calls.

## Decision

Plugins MUST declare a `signature` field in their manifest. The loader
verifies the signature against a `trusted_keys/` directory before any
plugin code is imported. Unsigned or wrongly-signed plugins are rejected.

Phase 1 ships HMAC-SHA256 verification (`PluginSignatureVerifier`); Phase 2
upgrades to ed25519 via PyNaCl when an operator opts into the `[plugins]`
extra.

## Consequences

- (+) Plugin supply chain is gated by org-controlled keys.
- (+) The zero-LLM gate (CI grep) extends naturally to plugin code.
- (–) Authors must manage key signing — friction for casual contributors.
