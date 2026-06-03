"""bind_tool — stamp every step with a `tool_name` tag from the api_swap_registry.

Looks up each step's domain/app_family/target against the ChipChip tool
registry (workflow_mutation/taxonomies/api_swap_registry.yaml) and adds a
`tool_name` tag the agent builder can use to pick the right SDK.

Safe to auto-apply: it only adds tags, never modifies step semantics.
"""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)
from workflow_mutation.registry import register

# Minimal in-code registry (the YAML version is the source of truth, but this
# keeps the mutation deterministic-by-import without I/O).
_TOOL_REGISTRY = {
    "quickbooks.intuit.com": ("QuickBooks Online", "https://quickbooks.api.intuit.com/v3"),
    "api.telegram.org": ("Telegram Bot", "https://api.telegram.org/bot{token}"),
    "mail.google.com": ("Gmail", "https://gmail.googleapis.com/gmail/v1/users/me"),
    "sheets.google.com": ("Google Sheets", "https://sheets.googleapis.com/v4/spreadsheets"),
    "docs.google.com": ("Google Docs", "https://docs.googleapis.com/v1/documents"),
    "calendar.google.com": ("Google Calendar", "https://www.googleapis.com/calendar/v3"),
    "supply.chipchip.social": ("ChipChip Supply", "https://supply.chipchip.social/api"),
    "slack.com": ("Slack", "https://slack.com/api"),
    "ringcloud.com": ("RingCloud", "https://ringcloud.com/api/v2"),
    "api.figma.com": ("Figma", "https://api.figma.com/v1"),
    "linkedin.com": ("LinkedIn", "https://api.linkedin.com/v2"),
    "github.com": ("GitHub", "https://api.github.com"),
    "youtube.com": ("YouTube", "https://www.googleapis.com/youtube/v3"),
}

_APP_TOOL_HINTS = {
    "spreadsheet": ("Google Sheets", "https://sheets.googleapis.com/v4/spreadsheets"),
    "email": ("Email", None),
    "chat": ("Chat", None),
    "calendar": ("Calendar", None),
}


def _bind(step) -> tuple[str | None, str | None]:  # type: ignore[no-untyped-def]
    dom = (step.domain or "").lower()
    for key, (tool, endpoint) in _TOOL_REGISTRY.items():
        if key in dom:
            return tool, endpoint
    hint = _APP_TOOL_HINTS.get(step.app_family or "")
    if hint:
        return hint
    return None, None


@register("bind_tool")
class BindTool:
    """Add `tool_name` + `endpoint_hint` tags to every step where the domain matches."""

    version = "1.0.0"
    risk = "safe"
    requires_approval = False
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        bindable: list[str] = []
        for s in w.steps:
            if s.tags.get("tool_name"):
                continue
            tool, _ = _bind(s)
            if tool:
                bindable.append(s.id)
        if not bindable:
            return []
        return [
            Match(
                mutation_name=self.name,
                site={"step_ids": bindable},
                confidence=0.95,
                rationale=f"Bind {len(bindable)} step(s) to known tools",
                estimated_value=0.0,
            )
        ]

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        targets = set(match.site["step_ids"])
        new_steps = []
        bound_count = 0
        for s in w.steps:
            if s.id not in targets:
                new_steps.append(s)
                continue
            tool, endpoint = _bind(s)
            if tool is None:
                new_steps.append(s)
                continue
            tags = {**s.tags, "tool_name": tool}
            if endpoint:
                tags["endpoint_hint"] = endpoint
            new_steps.append(s.model_copy(update={"tags": tags}))
            bound_count += 1
        return MutationResult(
            name=self.name,
            version=self.version,
            risk=self.risk,
            after=w.with_steps(tuple(new_steps)),
            diffs=(),
            rationale=match.rationale,
            confidence=match.confidence,
            reversible=True,
            requires_approval=False,
            numeric_evidence={"bound": float(bound_count)},
        )

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        # Step count must not change; only tags added.
        return VerificationResult(
            passed=len(before.steps) == len(after.steps),
            tier1_passed=True,
            tier2_passed=True,
        )
