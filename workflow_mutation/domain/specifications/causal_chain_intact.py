"""CausalChainIntactSpec — every effect's required input data still reachable."""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.specifications.base import Specification


class CausalChainIntactSpec(Specification):
    def is_satisfied_by(self, before: Workflow, after: Workflow) -> bool:
        after_ids = {s.id for s in after.steps}
        for s in after.steps:
            for p in s.prerequisites:
                if p not in after_ids:
                    return False
        return True
