"""Shared kernel — ISO-8601 timestamp utilities."""

from __future__ import annotations

from datetime import UTC, datetime


def now_iso_utc() -> str:
    return datetime.now(UTC).isoformat()


def parse_iso(s: str) -> datetime:
    return datetime.fromisoformat(s)
