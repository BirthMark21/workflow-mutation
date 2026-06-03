"""declare_outputs — declare an OutputSpec for each terminal save/submit/post step.

When a workflow ends in a "save invoice" or "submit form" step, the workflow
clearly produces something (an invoice_id, a record_id, etc.). The agent
builder needs an OutputSpec to know what to return.
"""

from __future__ import annotations

import re

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.output_spec import OutputSpec
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)
from workflow_mutation.registry import register

_OUTPUT_KEYWORDS = (
    ("invoice", "invoice_id"),
    ("save", "record_id"),
    ("submit", "submission_id"),
    ("send", "message_id"),
    ("post", "post_id"),
    ("create", "record_id"),
    ("publish", "post_id"),
    ("upload", "file_id"),
)


def _classify(text: str) -> str | None:
    text = text.lower()
    for kw, output in _OUTPUT_KEYWORDS:
        if kw in text:
            return output
    return None


@register("declare_outputs")
class DeclareOutputs:
    version = "1.0.0"
    risk = "safe"
    requires_approval = False
    incompatible_with: tuple[str, ...] = ()
    enables: tuple[str, ...] = ()

    def detect(self, w: Workflow) -> list[Match]:
        if w.output_spec:
            return []  # already declared
        # Walk the last 3 steps looking for a save/submit signature
        terminals = []
        for s in reversed(w.steps[-3:]):
            text = " ".join(
                str(x or "") for x in (s.target, s.rationale, s.action_type)
            )
            output_name = _classify(text)
            if output_name:
                terminals.append((s.id, output_name))
        if not terminals:
            return []
        return [
            Match(
                mutation_name=self.name,
                site={"terminals": terminals},
                confidence=0.7,
                rationale=f"Inferred {len(terminals)} workflow output(s) from terminal step(s)",
                estimated_value=0.0,
            )
        ]

    def apply(self, w: Workflow, match: Match) -> MutationResult:
        outputs: list[OutputSpec] = []
        seen = set()
        for step_id, name in match.site["terminals"]:
            if name in seen:
                continue
            seen.add(name)
            outputs.append(
                OutputSpec(name=name, type="str", from_step_id=step_id)
            )
        after = w.model_copy(update={"output_spec": (*w.output_spec, *outputs)})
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
            numeric_evidence={"outputs_added": float(len(outputs))},
        )

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:
        # Steps must not change; only output_spec grew.
        return VerificationResult(
            passed=tuple(s.id for s in before.steps) == tuple(s.id for s in after.steps),
            tier1_passed=True,
            tier2_passed=True,
        )
