# RB-009 — Plugin signature verification failure

## Symptoms
- Loader log: `PluginSignatureVerifier rejected plugin <name>`
- Alarm: any signature failure pages.

## Diagnostics
- Confirm `trusted_keys/` contains the publisher's key.
- Confirm the plugin's `signature` is a fresh hex string (not stale).
- Reproduce by re-running `python -m workflow_mutation` with `--log-level DEBUG`.

## Remediation
1. If the publisher is legitimate but the key rotated: import the new key into
   `trusted_keys/`.
2. If the publisher is unknown: do NOT add the key. Disable that plugin entry.
3. Capture the rejected manifest for forensic review.
