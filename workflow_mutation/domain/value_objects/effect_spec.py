"""EffectSpec — a declared external side-effect.

Verifier tier-2 enforces: every EffectSpec must still fire after mutation,
unless explicitly replaced by an equivalent (e.g., swap_ui_to_api replaces a
UI click effect with an API call effect on the same target).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

EffectKind = Literal["api_call", "file_write", "message_send", "db_write", "ui_action"]
EffectMutation = Literal["read", "write", "delete", "modify"]


class EffectSpec(BaseModel):
    model_config = ConfigDict(frozen=True)

    kind: EffectKind
    target: str  # endpoint / channel / path / table — kind-dependent
    mutation: EffectMutation = "write"
    from_step_ids: tuple[str, ...] = ()  # which step(s) cause this effect
