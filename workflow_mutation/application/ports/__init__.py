"""Application ports — outbound interfaces grouped by responsibility.

- repositories/   — data access (read + write to storage)
- gateways/       — external services (approval, exporter)
- infrastructure/ — low-level abstractions (clock, ID, event bus)
"""
