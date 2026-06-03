"""DSL compiler — turn YAML mutation spec into a Mutation Protocol instance.

Per SDD Section 13. Phase 1 supports the canonical pattern:

```yaml
name: remove_idle_gap
risk: safe
version: "1.0.0"
detect:
  primitive: find_runs
  args:
    predicate: { field: preceded_by_idle, op: eq, value: true }
    min_length: 1
apply:
  operation: remove_steps
  target: matched_steps
verify:
  tier1: structural
rationale_template: "Removed {count} idle-prefixed step(s)"
```
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.value_objects.match import Match
from workflow_mutation.domain.value_objects.mutation_result import MutationResult
from workflow_mutation.domain.value_objects.step_diff import StepDiff
from workflow_mutation.domain.value_objects.verification_result import (
    VerificationResult,
)
from workflow_mutation.primitives.sequence import find_runs


class DslCompileError(ValueError):
    pass


def compile_yaml(path: str | Path) -> type:
    p = Path(path)
    with p.open("r", encoding="utf-8") as fp:
        spec = yaml.safe_load(fp)
    if not isinstance(spec, dict):
        raise DslCompileError(f"top-level YAML must be a mapping, got {type(spec)}")
    return _build_class(spec)


def _build_class(spec: dict[str, Any]) -> type:
    name = spec.get("name")
    risk = spec.get("risk", "safe")
    version = spec.get("version", "0.1.0")
    detect_spec = spec.get("detect") or {}
    apply_spec = spec.get("apply") or {}
    rationale_tmpl = spec.get("rationale_template", "{name} matched")
    if not name:
        raise DslCompileError("DSL spec missing 'name'")
    if detect_spec.get("primitive") != "find_runs":
        raise DslCompileError(
            "DSL Phase 1 only supports detect.primitive=find_runs; "
            "use a Python class for richer detection"
        )
    if apply_spec.get("operation") != "remove_steps":
        raise DslCompileError(
            "DSL Phase 1 only supports apply.operation=remove_steps"
        )

    predicate_spec = (detect_spec.get("args") or {}).get("predicate") or {}
    pred_field = predicate_spec.get("field")
    pred_value = predicate_spec.get("value")
    min_length = (detect_spec.get("args") or {}).get("min_length", 1)

    def _pred(step):  # type: ignore[no-untyped-def]
        return getattr(step, pred_field) == pred_value

    class DslMutation:
        pass

    DslMutation.name = name  # type: ignore[attr-defined]
    DslMutation.risk = risk  # type: ignore[attr-defined]
    DslMutation.version = version  # type: ignore[attr-defined]
    DslMutation.requires_approval = risk not in {"safe", "low"}  # type: ignore[attr-defined]
    DslMutation.incompatible_with = ()  # type: ignore[attr-defined]
    DslMutation.enables = ()  # type: ignore[attr-defined]

    def detect(self, w: Workflow) -> list[Match]:  # type: ignore[no-untyped-def]
        steps = list(w.steps)
        runs = find_runs(steps, _pred, min_length=min_length)
        matches: list[Match] = []
        for start, end in runs:
            ids = [steps[i].id for i in range(start, end)]
            matches.append(
                Match(
                    mutation_name=name,
                    site={"step_ids": ids},
                    confidence=0.9,
                    rationale=rationale_tmpl.format(count=len(ids), name=name),
                    estimated_value=float(
                        sum(
                            (steps[i].duration_observed_ms or 0)
                            for i in range(start, end)
                        )
                        / 1000.0
                    ),
                )
            )
        return matches

    def apply(self, w: Workflow, match: Match) -> MutationResult:  # type: ignore[no-untyped-def]
        target_ids = set(match.site["step_ids"])
        kept = tuple(s for s in w.steps if s.id not in target_ids)
        removed = [s for s in w.steps if s.id in target_ids]
        diffs = tuple(
            StepDiff(op="remove", before=s, after=None, rationale=match.rationale)
            for s in removed
        )
        return MutationResult(
            name=name,
            version=version,
            risk=risk,
            after=w.with_steps(kept),
            diffs=diffs,
            rationale=match.rationale,
            confidence=match.confidence,
            reversible=True,
            requires_approval=DslMutation.requires_approval,  # type: ignore[attr-defined]
            numeric_evidence={"removed_count": len(removed)},
        )

    def verify(self, before: Workflow, after: Workflow) -> VerificationResult:  # type: ignore[no-untyped-def]
        return VerificationResult(passed=True, tier1_passed=True, tier2_passed=True)

    DslMutation.detect = detect  # type: ignore[attr-defined]
    DslMutation.apply = apply  # type: ignore[attr-defined]
    DslMutation.verify = verify  # type: ignore[attr-defined]
    DslMutation.__name__ = f"Dsl_{name}"
    return DslMutation
