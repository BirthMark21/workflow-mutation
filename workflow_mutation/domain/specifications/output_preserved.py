from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.specifications.base import Specification
from workflow_mutation.primitives.preservation import outputs_preserved


class OutputPreservedSpec(Specification):
    """Holds when every output_spec entry remains producible after mutation."""

    def is_satisfied_by(self, before: Workflow, after: Workflow) -> bool:
        ok, _ = outputs_preserved(before, after)
        return ok
