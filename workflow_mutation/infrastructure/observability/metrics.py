"""In-process metrics — counters + histograms emitted as structured logs.

This is intentionally NOT a Prometheus / OpenTelemetry client (the SDK runs
fully offline, no outbound network). External observability is achieved by
the host application scraping the log stream. Counters are exposed via
`snapshot()` for tests.
"""

from __future__ import annotations

from collections import defaultdict
from threading import Lock
from typing import Any


class Metrics:
    def __init__(self) -> None:
        self._counters: dict[tuple[str, tuple[tuple[str, str], ...]], float] = defaultdict(float)
        self._histograms: dict[
            tuple[str, tuple[tuple[str, str], ...]], list[float]
        ] = defaultdict(list)
        self._lock = Lock()

    @staticmethod
    def _label_key(labels: dict[str, str] | None) -> tuple[tuple[str, str], ...]:
        if not labels:
            return ()
        return tuple(sorted(labels.items()))

    def increment(
        self, name: str, *, value: float = 1.0, labels: dict[str, str] | None = None
    ) -> None:
        with self._lock:
            self._counters[(name, self._label_key(labels))] += value

    def observe(
        self, name: str, *, value: float, labels: dict[str, str] | None = None
    ) -> None:
        with self._lock:
            self._histograms[(name, self._label_key(labels))].append(value)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            counters = {
                self._render(k): v for k, v in self._counters.items()
            }
            hist = {self._render(k): list(v) for k, v in self._histograms.items()}
        return {"counters": counters, "histograms": hist}

    def reset(self) -> None:
        with self._lock:
            self._counters.clear()
            self._histograms.clear()

    @staticmethod
    def _render(key: tuple[str, tuple[tuple[str, str], ...]]) -> str:
        name, labels = key
        if not labels:
            return name
        rendered = ",".join(f"{k}={v}" for k, v in labels)
        return f"{name}{{{rendered}}}"


_GLOBAL = Metrics()


def metrics() -> Metrics:
    """Return the process-wide singleton."""
    return _GLOBAL
