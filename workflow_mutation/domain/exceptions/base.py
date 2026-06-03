"""DomainError — base class for all SDK domain errors."""

from __future__ import annotations


class DomainError(Exception):
    """Base class for all SDK domain errors.

    All other exceptions in domain.exceptions inherit from this. Infrastructure
    adapters translate infrastructure-specific errors (e.g., sqlite3.Error)
    into DomainErrors before they cross the layer boundary.
    """
