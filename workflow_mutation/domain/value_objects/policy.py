"""Policy — configuration governing planner behaviour. Immutable value object."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from workflow_mutation.domain.value_objects.risk_level import RISK_ORDER, RiskLevel


class Policy(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str = "custom"
    max_risk: RiskLevel = "safe"
    blocklist: tuple[str, ...] = ()
    allowlist: tuple[str, ...] = ()
    min_calibrated_confidence: float = 0.0
    require_approval_above: RiskLevel = "low"
    max_duration_drop_pct: float = 80.0
    auto_blocklist_threshold: float = 0.4
    enable_cross_staff_mutations: bool = True
    enable_marketplace_borrowing: bool = False
    tenant_id: str | None = None

    def risk_allowed(self, risk: RiskLevel) -> bool:
        return RISK_ORDER[risk] <= RISK_ORDER[self.max_risk]

    def needs_approval(self, risk: RiskLevel) -> bool:
        return RISK_ORDER[risk] > RISK_ORDER[self.require_approval_above]

    def mutation_allowed(self, name: str) -> bool:
        if name in self.blocklist:
            return False
        return not (self.allowlist and name not in self.allowlist)


# Built-in named policies (constants exported from policies module)
SAFE_ONLY = Policy(name="safe_only", max_risk="safe", require_approval_above="safe")
STANDARD = Policy(name="standard", max_risk="medium", require_approval_above="low")
AGGRESSIVE = Policy(name="aggressive", max_risk="high", require_approval_above="medium")
AUDIT_ONLY = Policy(name="audit_only", max_risk="high", require_approval_above="safe")

_BUILTINS: dict[str, Policy] = {
    "safe_only": SAFE_ONLY,
    "standard": STANDARD,
    "aggressive": AGGRESSIVE,
    "audit_only": AUDIT_ONLY,
}


def get_policy(name: str) -> Policy:
    """Look up a built-in policy by name."""
    if name not in _BUILTINS:
        raise KeyError(f"unknown policy: {name!r} (known: {sorted(_BUILTINS)})")
    return _BUILTINS[name]
