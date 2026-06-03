"""Mutation registry — decorator-based registration with autodiscovery.

Each mutation file imports `register` and decorates its class:

    @register("remove_idle_gap")
    class RemoveIdleGap:
        version = "1.0.0"
        risk = "safe"
        ...

`autodiscover()` walks `workflow_mutation.library` and imports every module,
which triggers the `@register` decorators. Idempotent; safe to call repeatedly.
"""

from __future__ import annotations

import importlib
import pkgutil
from typing import Any

_REGISTRY: dict[str, type[Any]] = {}
_AUTODISCOVERED: bool = False


def register(name: str) -> Any:
    """Decorator: register a mutation class under a given name.

    Validates protocol shape at registration time. Re-registering a name is an
    error (prevents silent overrides).
    """

    def decorator(cls: type[Any]) -> type[Any]:
        if name in _REGISTRY:
            raise ValueError(
                f"duplicate mutation registration: '{name}' "
                f"(existing: {_REGISTRY[name].__module__}.{_REGISTRY[name].__name__}, "
                f"new: {cls.__module__}.{cls.__name__})"
            )
        cls.name = name
        for method in ("detect", "apply", "verify"):
            if not callable(getattr(cls, method, None)):
                raise TypeError(f"mutation '{name}' must implement {method}()")
        for attr in ("version", "risk"):
            if not hasattr(cls, attr):
                raise TypeError(
                    f"mutation '{name}' must declare class attribute {attr!r}"
                )
        _REGISTRY[name] = cls
        return cls

    return decorator


def get(name: str) -> type[Any]:
    autodiscover()
    if name not in _REGISTRY:
        raise KeyError(
            f"unknown mutation: '{name}' (registered: {sorted(_REGISTRY.keys())})"
        )
    return _REGISTRY[name]


def all_mutations() -> list[type[Any]]:
    autodiscover()
    return list(_REGISTRY.values())


def autodiscover() -> None:
    """Import every module under `workflow_mutation.library` to populate the registry."""
    global _AUTODISCOVERED
    if _AUTODISCOVERED:
        return
    _AUTODISCOVERED = True

    try:
        from workflow_mutation import library
    except ImportError:
        return

    for mod_info in pkgutil.walk_packages(
        library.__path__, prefix="workflow_mutation.library."
    ):
        if mod_info.ispkg:
            continue
        try:
            importlib.import_module(mod_info.name)
        except ImportError as exc:
            import logging

            logging.getLogger(__name__).warning(
                "autodiscover: failed to import %s: %s", mod_info.name, exc
            )


def _reset_for_tests() -> None:
    """Test-only: clear the registry. Don't call this in production code."""
    global _AUTODISCOVERED
    _REGISTRY.clear()
    _AUTODISCOVERED = False
