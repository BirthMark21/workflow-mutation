"""AgentReadinessEvaluator — score a workflow's fitness for agent building.

Six dimensions, each 0.0 or 1.0; total in [0, 6]:
1. clean_steps     — no idle gaps / interruptions / back-nav still present
2. has_trigger     — trigger.kind != "manual" OR a rationale is set
3. has_parameters  — at least one WorkflowParameter declared
4. has_tool_bindings — every step has a tool_name tag
5. has_outputs     — at least one OutputSpec entry
6. has_effects     — at least one EffectSpec entry

This is the headline metric for "is this workflow ready for the agent builder?".
"""

from __future__ import annotations

from dataclasses import dataclass

from workflow_mutation.domain.entities.workflow import Workflow


@dataclass(frozen=True)
class AgentReadinessReport:
    workflow_id: str
    clean_steps: float
    has_trigger: float
    has_parameters: float
    has_tool_bindings: float
    has_outputs: float
    has_effects: float

    @property
    def total(self) -> float:
        return (
            self.clean_steps
            + self.has_trigger
            + self.has_parameters
            + self.has_tool_bindings
            + self.has_outputs
            + self.has_effects
        )

    @property
    def percent(self) -> float:
        return self.total / 6.0 * 100.0

    @property
    def missing(self) -> tuple[str, ...]:
        out: list[str] = []
        for name, val in (
            ("clean_steps", self.clean_steps),
            ("has_trigger", self.has_trigger),
            ("has_parameters", self.has_parameters),
            ("has_tool_bindings", self.has_tool_bindings),
            ("has_outputs", self.has_outputs),
            ("has_effects", self.has_effects),
        ):
            if val < 0.5:
                out.append(name)
        return tuple(out)


class AgentReadinessEvaluator:
    """Pure function over a Workflow. Returns an AgentReadinessReport."""

    def evaluate(self, w: Workflow) -> AgentReadinessReport:
        # 1. Clean steps — no idle/interruption/back-nav left behind
        clean = 1.0
        for s in w.steps:
            if s.preceded_by_idle:
                clean = 0.0
                break

        # 2. Trigger present
        has_trigger = 1.0 if (
            w.trigger
            and (w.trigger.kind != "manual" or w.trigger.expression or w.trigger.rationale)
        ) else 0.0

        # 3. Parameters declared
        has_parameters = 1.0 if w.parameters else 0.0

        # 4. Tool bindings on every step
        if not w.steps:
            has_tool_bindings = 0.0
        else:
            has_tool_bindings = 1.0 if all(
                s.tags.get("tool_name") or s.tags.get("ui_to_api_swap")
                for s in w.steps
            ) else 0.0

        # 5. Outputs declared
        has_outputs = 1.0 if w.output_spec else 0.0

        # 6. Effects declared
        has_effects = 1.0 if w.effect_set else 0.0

        return AgentReadinessReport(
            workflow_id=w.id,
            clean_steps=clean,
            has_trigger=has_trigger,
            has_parameters=has_parameters,
            has_tool_bindings=has_tool_bindings,
            has_outputs=has_outputs,
            has_effects=has_effects,
        )
