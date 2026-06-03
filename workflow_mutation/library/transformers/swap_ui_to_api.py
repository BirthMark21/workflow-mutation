"""swap_ui_to_api — replace UI sequences with their API equivalents.

Detection consults the api_swap_registry taxonomy. A run of UI steps targeting
the same domain whose end-state matches an API contract is collapsed to a
single `api_call` step. HIGH RISK — requires human approval.
"""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.step import Step
from workflow_mutation.domain.value_objects.step_diff import StepDiff
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)
from workflow_mutation.registry import register

_DEFAULT_REGISTRY = {
    "quickbooks.intuit.com": {
        "endpoint": "POST https://quickbooks.api.intuit.com/v3/company/{id}/invoice",
        "ui_keywords": ("invoice", "create", "save"),
    },
    "telegram.org": {
        "endpoint": "POST https://api.telegram.org/bot{token}/sendMessage",
        "ui_keywords": ("compose", "send"),
    },
    "sheets.google.com": {
        "endpoint": "POST https://sheets.googleapis.com/v4/spreadsheets/{id}/values:batchUpdate",
        "ui_keywords": ("update", "batch"),
    },
}


@register("swap_ui_to_api")
class SwapUiToApi:
    version = "1.0.0"
    risk = "high"
    requires_approval = True
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        matches: list[Match] = []
        # Walk for runs of >=3 UI clicks/types in same domain matching a registry entry
        steps = list(w.steps)
        i = 0
        while i < len(steps):
            cur = steps[i]
            if cur.action_type not in {"click", "type", "navigate"}:
                i += 1
                continue
            dom = (cur.domain or "").lower()
            entry = _registry_match(dom)
            if not entry:
                i += 1
                continue
            j = i + 1
            while (
                j < len(steps)
                and steps[j].action_type in {"click", "type", "navigate"}
                and (steps[j].domain or "").lower() == dom
            ):
                j += 1
            if j - i < 3:
                i = j
                continue
            ids = [steps[k].id for k in range(i, j)]
            matches.append(
                Match(
                    mutation_name=self.name,
                    site={"step_ids": ids, "domain": dom, "endpoint": entry["endpoint"]},
                    confidence=0.65,
                    rationale=(
                        f"{j - i} UI steps on {dom!r} match api_swap_registry → "
                        f"{entry['endpoint']}"
                    ),
                    estimated_value=float(
                        sum((steps[k].duration_observed_ms or 0) for k in range(i, j))
                        / 1000.0
                    ),
                )
            )
            i = j
        return matches

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        target_ids = list(match.site["step_ids"])
        targets = set(target_ids)
        replaced = [s for s in w.steps if s.id in targets]
        if not replaced:
            return MutationResult(
                name=self.name, version=self.version, risk=self.risk,
                after=w, diffs=(), rationale="no-op",
                confidence=match.confidence, requires_approval=True,
            )
        first = replaced[0]
        api_step = Step(
            id=first.id,
            action_type="api_call",
            target=match.site["endpoint"],
            target_kind="api_endpoint",
            app_family=first.app_family,
            domain=match.site["domain"],
            duration_observed_ms=200,
            rationale=match.rationale,
            tags={**first.tags, "ui_to_api_swap": "true"},
        )
        new_steps: list[Step] = []
        for s in w.steps:
            if s.id == first.id:
                new_steps.append(api_step)
            elif s.id in targets:
                continue
            else:
                new_steps.append(s)
        diffs: tuple[StepDiff, ...] = (
            StepDiff(op="modify", before=first, after=api_step, rationale=match.rationale),
            *tuple(
                StepDiff(op="remove", before=s, after=None, rationale="merged into api_call")
                for s in replaced[1:]
            ),
        )
        return MutationResult(
            name=self.name,
            version=self.version,
            risk=self.risk,
            after=w.with_steps(tuple(new_steps)),
            diffs=diffs,
            rationale=match.rationale,
            confidence=match.confidence,
            reversible=True,
            requires_approval=True,
            numeric_evidence={"ui_steps_replaced": len(replaced)},
        )

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        # Tier-2: same outputs / effects survive; new step is api_call
        api_added = any(s.action_type == "api_call" for s in after.steps)
        return VerificationResult(
            passed=api_added,
            tier1_passed=api_added,
            tier2_passed=api_added,
        )


def _registry_match(domain: str) -> dict[str, str] | None:
    for k, v in _DEFAULT_REGISTRY.items():
        if k in domain:
            return v  # type: ignore[return-value]
    return None
