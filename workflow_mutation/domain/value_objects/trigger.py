"""Trigger — when a workflow fires."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

TriggerKind = Literal["manual", "cron", "event", "webhook"]


class Trigger(BaseModel):
    """When (and why) a workflow runs.

    `expression`: cron string / event filter / webhook path (kind-dependent).
    `rationale`: explanation of how this trigger was inferred (e.g. from N occurrences).
    """

    model_config = ConfigDict(frozen=True)

    kind: TriggerKind = "manual"
    expression: str | None = None
    rationale: str | None = None
