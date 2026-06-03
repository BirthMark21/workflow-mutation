"""WorkflowFactory — assembles a Workflow aggregate from raw matebackend rows.

Converts the noisy `pdd_instance` + `pdd_execution_step` row shape into the
clean Workflow IR. Pure: no I/O.
"""

from __future__ import annotations

from typing import Any

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.step import Step


def _norm_action(raw: str | None) -> str:
    """Map upstream free-form action labels to the IR's ActionType."""
    if not raw:
        return "click"
    raw = raw.strip().lower()
    aliases = {
        "tap": "click",
        "press": "click",
        "input": "type",
        "key": "type",
        "open": "navigate",
        "goto": "navigate",
        "load": "navigate",
        "wait_idle": "wait",
        "delay": "wait",
        "fetch": "api_call",
        "request": "api_call",
        "post": "api_call",
        "get": "api_call",
    }
    return aliases.get(raw, raw if raw in {
        "click", "type", "navigate", "scroll", "drag", "select",
        "api_call", "decision", "wait", "notify", "guard",
        "form_fill", "batch_op", "subroutine_call", "watch", "parse", "verify",
    } else "click")


class WorkflowFactory:
    @staticmethod
    def from_pdd_rows(
        *,
        workflow_id: str,
        name: str,
        goal: str,
        source_user: str,
        pdd_steps: list[dict[str, Any]],
        source_pdd_id: str | None = None,
    ) -> Workflow:
        steps: list[Step] = []
        for row in pdd_steps:
            steps.append(
                Step(
                    id=str(row.get("id") or row.get("step_id") or row.get("event_id")),
                    action_type=_norm_action(row.get("action_type") or row.get("action")),  # type: ignore[arg-type]
                    target=row.get("target") or row.get("element_target"),
                    target_kind=row.get("target_kind") or "unknown",
                    app_family=row.get("app_family") or "unknown",
                    domain=row.get("domain"),
                    duration_observed_ms=row.get("duration_ms"),
                    preceded_by_idle=bool(row.get("preceded_by_idle", False)),
                    caused_state_change=bool(row.get("caused_state_change", True)),
                    is_destructive=bool(row.get("is_destructive", False)),
                    has_input_data=bool(row.get("has_input_data", False)),
                    confidence=float(row.get("confidence", 1.0)),
                    rationale=row.get("rationale"),
                )
            )
        return Workflow(
            id=workflow_id,
            name=name,
            goal=goal,
            source_user=source_user,
            source_pdd_id=source_pdd_id,
            steps=tuple(steps),
        )
