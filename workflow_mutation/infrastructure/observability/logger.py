"""Logger adapter — structlog-based structured logging.

Falls back to stdlib logging if structlog is unavailable. Use `get_logger()`
everywhere; never use stdlib `logging.getLogger` directly so log format stays
consistent.
"""

from __future__ import annotations

import logging
import sys
from typing import Any


def _setup_stdlib() -> None:
    """Configure stdlib logging once with a JSON-friendly format."""
    root = logging.getLogger()
    if root.handlers:
        return  # already configured
    handler = logging.StreamHandler(stream=sys.stderr)
    handler.setFormatter(
        logging.Formatter(
            fmt="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
    )
    root.addHandler(handler)
    root.setLevel(logging.INFO)


_STRUCTLOG_AVAILABLE: bool | None = None


def _try_structlog() -> Any:
    global _STRUCTLOG_AVAILABLE
    if _STRUCTLOG_AVAILABLE is False:
        return None
    try:
        import structlog  # type: ignore[import-untyped]

        _STRUCTLOG_AVAILABLE = True
        structlog.configure(
            processors=[
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.add_log_level,
                structlog.processors.StackInfoRenderer(),
                structlog.dev.ConsoleRenderer(),
            ],
        )
        return structlog
    except ImportError:
        _STRUCTLOG_AVAILABLE = False
        return None


def get_logger(name: str) -> Any:
    """Return a logger. Prefers structlog when available, falls back to stdlib."""
    sl = _try_structlog()
    if sl is not None:
        return sl.get_logger(name)
    _setup_stdlib()
    return logging.getLogger(name)
