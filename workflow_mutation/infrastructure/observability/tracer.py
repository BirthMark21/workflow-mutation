"""Performance tracer / profiler — wraps a block in a timing span.

Used by `@profile_primitive` decorators and use-case `with tracer.span(...)`.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager

logger = logging.getLogger("workflow_mutation.perf")


class Tracer:
    def __init__(self, *, slow_threshold_ms: int = 100) -> None:
        self._slow_threshold_ms = slow_threshold_ms

    @contextmanager
    def span(self, name: str, **fields: str | int | float) -> Iterator[None]:
        start = time.perf_counter()
        try:
            yield
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            if elapsed_ms >= self._slow_threshold_ms:
                logger.warning(
                    "SLOW_SPAN name=%s ms=%.2f %s",
                    name,
                    elapsed_ms,
                    " ".join(f"{k}={v}" for k, v in fields.items()),
                )
            else:
                logger.debug(
                    "span name=%s ms=%.2f %s",
                    name,
                    elapsed_ms,
                    " ".join(f"{k}={v}" for k, v in fields.items()),
                )


def profile_primitive(name: str):  # type: ignore[no-untyped-def]
    """Decorator: log slow primitive invocations."""
    tracer = Tracer()

    def decorator(fn):  # type: ignore[no-untyped-def]
        def wrapper(*args, **kwargs):  # type: ignore[no-untyped-def]
            with tracer.span(name):
                return fn(*args, **kwargs)

        wrapper.__wrapped__ = fn  # type: ignore[attr-defined]
        wrapper.__name__ = fn.__name__
        wrapper.__doc__ = fn.__doc__
        return wrapper

    return decorator
