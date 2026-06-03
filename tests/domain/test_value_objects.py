"""Tests for value objects: typed IDs, Policy, MutationResult, etc."""

from __future__ import annotations

import pytest

from workflow_mutation.domain.value_objects.confidence_score import ConfidenceScore
from workflow_mutation.domain.value_objects.ids import (
    MutationRunId,
    StepId,
    WorkflowId,
)
from workflow_mutation.domain.value_objects.policy import (
    AGGRESSIVE,
    AUDIT_ONLY,
    SAFE_ONLY,
    STANDARD,
    Policy,
    get_policy,
)


class TestTypedIds:
    def test_wraps_and_unwraps_string(self) -> None:
        wid = WorkflowId("wf-1")
        assert str(wid) == "wf-1"
        assert wid.root == "wf-1"

    def test_distinct_id_types(self) -> None:
        # Each id is its own type; they're not interchangeable at the type level
        wid = WorkflowId("x")
        sid = StepId("x")
        mrid = MutationRunId("x")
        assert type(wid) is not type(sid)
        assert type(wid) is not type(mrid)


class TestPolicy:
    def test_safe_only_blocks_higher_risks(self) -> None:
        p = SAFE_ONLY
        assert p.risk_allowed("safe")
        assert not p.risk_allowed("low")
        assert not p.risk_allowed("medium")
        assert not p.risk_allowed("high")

    def test_standard_allows_through_medium(self) -> None:
        p = STANDARD
        assert p.risk_allowed("safe")
        assert p.risk_allowed("low")
        assert p.risk_allowed("medium")
        assert not p.risk_allowed("high")

    def test_aggressive_allows_all(self) -> None:
        for r in ("safe", "low", "medium", "high"):
            assert AGGRESSIVE.risk_allowed(r)  # type: ignore[arg-type]

    def test_blocklist(self) -> None:
        p = Policy(name="t", blocklist=("remove_idle_gap",))
        assert not p.mutation_allowed("remove_idle_gap")
        assert p.mutation_allowed("anything_else")

    def test_allowlist(self) -> None:
        p = Policy(name="t", allowlist=("foo",))
        assert p.mutation_allowed("foo")
        assert not p.mutation_allowed("bar")

    def test_needs_approval(self) -> None:
        # Standard requires approval above "low"
        assert not STANDARD.needs_approval("safe")
        assert not STANDARD.needs_approval("low")
        assert STANDARD.needs_approval("medium")
        assert STANDARD.needs_approval("high")

    def test_get_policy_known(self) -> None:
        assert get_policy("safe_only") is SAFE_ONLY
        assert get_policy("standard") is STANDARD
        assert get_policy("aggressive") is AGGRESSIVE
        assert get_policy("audit_only") is AUDIT_ONLY

    def test_get_policy_unknown(self) -> None:
        with pytest.raises(KeyError):
            get_policy("nonexistent")


class TestConfidenceScore:
    def test_effective_uses_calibrated_when_present(self) -> None:
        c = ConfidenceScore(raw=0.9, calibrated=0.6)
        assert c.effective == 0.6

    def test_effective_falls_back_to_raw(self) -> None:
        c = ConfidenceScore(raw=0.9)
        assert c.effective == 0.9
