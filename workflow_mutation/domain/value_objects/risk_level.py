"""Risk level — ordinal classification of a mutation's blast radius."""

from __future__ import annotations

from typing import Literal

RiskLevel = Literal["safe", "low", "medium", "high"]

RISK_ORDER: dict[RiskLevel, int] = {
    "safe": 0,
    "low": 1,
    "medium": 2,
    "high": 3,
}
