"""EssentialityEvaluator — counterfactual essentiality scoring per step.

A step is "essential" if removing it would break downstream dependencies,
delete an output_spec target, or sever an effect's input chain.

Deterministic. No I/O, no LLM.
"""

from __future__ import annotations

from dataclasses import dataclass

from workflow_mutation.domain.entities.workflow import Workflow


@dataclass(frozen=True)
class EssentialityReport:
    step_id: str
    essentiality: float  # 0.0 = removable, 1.0 = load-bearing
    breaks_prereqs: int
    breaks_outputs: int
    breaks_effects: int


class EssentialityEvaluator:
    """Score how essential each step is. Pure function over the IR."""

    def evaluate(self, workflow: Workflow) -> list[EssentialityReport]:
        out: list[EssentialityReport] = []
        for s in workflow.steps:
            broken_prereqs = sum(
                1 for other in workflow.steps if s.id in other.prerequisites
            )
            broken_outputs = sum(
                1 for o in workflow.output_spec if o.from_step_id == s.id
            )
            broken_effects = sum(
                1 for e in workflow.effect_set if s.id in e.from_step_ids
            )
            # 1.0 if any breakage; weighted otherwise
            score = (
                1.0
                if (broken_prereqs + broken_outputs + broken_effects) > 0
                else max(0.0, (s.confidence or 0.0) - 0.5)
            )
            score = min(1.0, score)
            out.append(
                EssentialityReport(
                    step_id=s.id,
                    essentiality=score,
                    breaks_prereqs=broken_prereqs,
                    breaks_outputs=broken_outputs,
                    breaks_effects=broken_effects,
                )
            )
        return out

    def essential_ids(
        self, workflow: Workflow, *, threshold: float = 0.5
    ) -> frozenset[str]:
        return frozenset(
            r.step_id for r in self.evaluate(workflow) if r.essentiality >= threshold
        )
