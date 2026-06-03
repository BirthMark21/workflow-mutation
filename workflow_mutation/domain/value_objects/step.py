"""Step value object — one node in the workflow DAG.

A Step is observable: every field has a concrete source in telemetry or a
deterministic derivation rule. Steps are immutable; mutations produce new
Step instances via model_copy().
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ActionType = Literal[
    "click",
    "type",
    "navigate",
    "scroll",
    "drag",
    "select",
    "api_call",
    "decision",
    "wait",
    "notify",
    "guard",
    "form_fill",
    "batch_op",
    "subroutine_call",
    "watch",
    "parse",
    "verify",
]

TargetKind = Literal[
    "button",
    "link",
    "input_field",
    "menu_item",
    "url",
    "api_endpoint",
    "file_path",
    "email_inbox",
    "spreadsheet_cell",
    "doc",
    "table_in_email_body",
    "unknown",
]

AppFamily = Literal[
    "browser",
    "spreadsheet",
    "email",
    "chat",
    "file_explorer",
    "ide",
    "shell",
    "video",
    "social",
    "calendar",
    "unknown",
]


class StepInput(BaseModel):
    """One named input to a Step. Source = literal | parameter | previous_step | trigger."""

    model_config = ConfigDict(frozen=True)

    name: str
    value: str | int | float | bool | None = None
    source: Literal["literal", "parameter", "previous_step", "trigger"] = "literal"
    bound_step_id: str | None = None
    parameter_name: str | None = None


class StepOutput(BaseModel):
    """One named output produced by a Step."""

    model_config = ConfigDict(frozen=True)

    name: str
    type: str  # "string", "number", "json", "url", ...


class Step(BaseModel):
    """One node in the workflow DAG. Immutable."""

    model_config = ConfigDict(frozen=True)

    id: str
    action_type: ActionType
    target_kind: TargetKind = "unknown"
    target: str | None = None
    target_hash: str | None = None
    app_family: AppFamily = "unknown"
    domain: str | None = None

    inputs: tuple[StepInput, ...] = ()
    outputs: tuple[StepOutput, ...] = ()
    prerequisites: tuple[str, ...] = ()  # tuple[StepId-as-str] — referencing other step ids

    duration_observed_ms: int | None = None
    payload_size: int | None = None

    preceded_by_idle: bool = False
    caused_state_change: bool = True
    is_destructive: bool = False
    has_input_data: bool = False
    data_lineage: tuple[str, ...] = ()

    confidence: float = 1.0
    causality_score: float | None = None
    source_event_ids: tuple[int, ...] = ()

    tags: dict[str, str] = Field(default_factory=dict)
    cluster_id: str | None = None
    template_id: str | None = None

    rationale: str | None = None
