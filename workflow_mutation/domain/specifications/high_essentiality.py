"""HighEssentialitySpec — a step is essential (counterfactual removal would harm)."""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.specifications.base import Specification


class HighEssentialitySpec(Specification):
    """Counterfactual essentiality: removing any of these steps must not happen.

    Default `essential_step_ids` = empty. Mutation authors / analysts populate.
    """

    def __init__(self, *, essential_step_ids: frozenset[str] = frozenset()) -> None:
        self._essential = essential_step_ids

    def is_satisfied_by(self, before: Workflow, after: Workflow) -> bool:
        after_ids = {s.id for s in after.steps}
        return all(sid in after_ids for sid in self._essential)
