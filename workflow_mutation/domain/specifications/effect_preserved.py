from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.specifications.base import Specification
from workflow_mutation.primitives.preservation import effects_preserved


class EffectPreservedSpec(Specification):
    """Holds when every effect_set entry remains in the post-mutation workflow."""

    def is_satisfied_by(self, before: Workflow, after: Workflow) -> bool:
        ok, _ = effects_preserved(before, after)
        return ok
