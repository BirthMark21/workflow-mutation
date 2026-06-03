"""PluginSignatureVerifier — ed25519-style signature gate (stdlib hashlib HMAC fallback).

The full SDD calls for ed25519 (PyNaCl), but to keep dependencies minimal we
ship an HMAC-SHA256 gate by default and document upgrading to ed25519 for
production. The gate enforces:

- Plugin manifest declares `signature` field
- A trusted-keys directory holds `*.key` files
- For each key, we test HMAC(key, manifest_content) == signature

Plugins that fail are rejected by the loader. Keys never leave the box.
"""

from __future__ import annotations

import hashlib
import hmac
from pathlib import Path


class PluginSignatureVerifier:
    def __init__(self, trusted_keys_dir: str | Path) -> None:
        self._dir = Path(trusted_keys_dir)

    def verify(self, *, manifest_bytes: bytes, signature_hex: str) -> bool:
        if not self._dir.exists():
            return False
        try:
            sig = bytes.fromhex(signature_hex)
        except ValueError:
            return False
        for key_file in self._dir.glob("*.key"):
            try:
                key = key_file.read_bytes().strip()
            except OSError:
                continue
            mac = hmac.new(key, manifest_bytes, hashlib.sha256).digest()
            if hmac.compare_digest(mac, sig):
                return True
        return False
