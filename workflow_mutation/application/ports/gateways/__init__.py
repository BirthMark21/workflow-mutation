"""Gateway ports — interfaces to external services (approval, exporter)."""

from workflow_mutation.application.ports.gateways.approval_gateway import (
    ApprovalGateway,
)

__all__ = ["ApprovalGateway"]
