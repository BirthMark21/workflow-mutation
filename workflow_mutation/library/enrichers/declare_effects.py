"""declare_effects — declare an EffectSpec for steps that change external state.

When a workflow has an `api_call` or a destructive submit/send, that's an
external effect the agent must know about (for retries, idempotency, audit).
"""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.effect_spec import EffectSpec
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)
from workflow_mutation.registry import register


@register("declare_effects")
class DeclareEffects:
    version = "1.0.0"
    risk = "safe"
    requires_approval = False
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        if w.effect_set:
            return []
        candidates: list[tuple[str, str, str]] = []  # (step_id, kind, target)
        for s in w.steps:
            if s.action_type == "api_call":
                candidates.append(
                    (s.id, "api_call", s.target or "<unknown_endpoint>")
                )
            elif s.is_destructive:
                # Destructive UI action; we don't have a "state_change" kind,
                # so model it as "ui_action".
                candidates.append(
                    (s.id, "ui_action", s.target or s.app_family or "<unknown>")
                )
            elif s.action_type == "notify":
                candidates.append(
                    (s.id, "message_send", s.target or s.app_family or "<unknown>")
                )
        if not candidates:
            return []
        return [
            Match(
                mutation_name=self.name,
                site={"effects": candidates},
                confidence=0.85,
                rationale=f"Declared {len(candidates)} external effect(s)",
                estimated_value=0.0,
            )
        ]

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        effects = tuple(
            EffectSpec(kind=kind, target=tgt, from_step_ids=(sid,))
            for sid, kind, tgt in match.site["effects"]
        )
        after = w.model_copy(update={"effect_set": (*w.effect_set, *effects)})
        return MutationResult(
            name=self.name,
            version=self.version,
            risk=self.risk,
            after=after,
            diffs=(),
            rationale=match.rationale,
            confidence=match.confidence,
            reversible=True,
            requires_approval=False,
            numeric_evidence={"effects_added": float(len(effects))},
        )

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        return VerificationResult(
            passed=tuple(s.id for s in before.steps) == tuple(s.id for s in after.steps),
            tier1_passed=True,
            tier2_passed=True,
        )
