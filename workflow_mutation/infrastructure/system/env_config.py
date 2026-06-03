"""Environment configuration adapter.

Loads YAML config + env-var overrides. Pure-Python; no remote secret backends
(intentional — the SDK runs offline).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class EnvConfig:
    default_policy: str = "safe_only"
    provenance_db_path: str = "./mutations.db"
    matebackend_workflows_db_path: str = "../matebackend/workflows.db"
    taxonomy_dir: str = "./workflow_mutation/taxonomies"
    verifier_max_duration_drop_pct: float = 80.0
    auto_blocklist_threshold: float = 0.4
    auto_blocklist_min_samples: int = 50
    enable_calibration: bool = True
    enable_cross_staff: bool = True
    enable_marketplace: bool = False
    enable_evolutionary: bool = False
    enable_plugins: bool = False
    tenant_mode: str = "multi"
    log_slow_threshold_ms: int = 100


def load_env_config(path: str | Path | None = None) -> EnvConfig:
    base: dict[str, Any] = {}
    if path is not None:
        p = Path(path)
        if p.exists():
            with p.open("r", encoding="utf-8") as fp:
                data = yaml.safe_load(fp) or {}
            base = _flatten(data)
    overrides = _from_env()
    merged = {**base, **overrides}
    valid = {f for f in EnvConfig.__dataclass_fields__}
    return EnvConfig(**{k: v for k, v in merged.items() if k in valid})


def _flatten(data: dict[str, Any]) -> dict[str, Any]:
    """Flatten the SDD's nested YAML shape into EnvConfig's flat fields."""
    out: dict[str, Any] = {}
    if "default_policy" in data:
        out["default_policy"] = data["default_policy"]
    if "provenance_db_path" in data:
        out["provenance_db_path"] = data["provenance_db_path"]
    if "matebackend_workflows_db_path" in data:
        out["matebackend_workflows_db_path"] = data["matebackend_workflows_db_path"]
    if "taxonomy_dir" in data:
        out["taxonomy_dir"] = data["taxonomy_dir"]
    verifier = data.get("verifier") or {}
    if "max_duration_drop_pct" in verifier:
        out["verifier_max_duration_drop_pct"] = float(verifier["max_duration_drop_pct"])
    outcome = data.get("outcome_loop") or {}
    if "auto_blocklist_threshold" in outcome:
        out["auto_blocklist_threshold"] = float(outcome["auto_blocklist_threshold"])
    if "auto_blocklist_min_samples" in outcome:
        out["auto_blocklist_min_samples"] = int(outcome["auto_blocklist_min_samples"])
    cal = data.get("calibration") or {}
    if "enabled" in cal:
        out["enable_calibration"] = bool(cal["enabled"])
    cs = data.get("cross_staff") or {}
    if "enabled" in cs:
        out["enable_cross_staff"] = bool(cs["enabled"])
    mk = data.get("marketplace") or {}
    if "enabled" in mk:
        out["enable_marketplace"] = bool(mk["enabled"])
    evo = data.get("evolutionary") or {}
    if "enabled" in evo:
        out["enable_evolutionary"] = bool(evo["enabled"])
    pl = data.get("plugins") or {}
    if "enabled" in pl:
        out["enable_plugins"] = bool(pl["enabled"])
    ten = data.get("tenancy") or {}
    if "mode" in ten:
        out["tenant_mode"] = ten["mode"]
    prof = data.get("profiler") or {}
    if "log_slow_threshold_ms" in prof:
        out["log_slow_threshold_ms"] = int(prof["log_slow_threshold_ms"])
    return out


def _from_env() -> dict[str, Any]:
    out: dict[str, Any] = {}
    mapping = {
        "WM_DEFAULT_POLICY": ("default_policy", str),
        "WM_PROVENANCE_DB_PATH": ("provenance_db_path", str),
        "WM_MATEBACKEND_WORKFLOWS_DB_PATH": ("matebackend_workflows_db_path", str),
        "WM_TAXONOMY_DIR": ("taxonomy_dir", str),
        "WM_AUTO_BLOCKLIST_THRESHOLD": ("auto_blocklist_threshold", float),
        "WM_AUTO_BLOCKLIST_MIN_SAMPLES": ("auto_blocklist_min_samples", int),
        "WM_ENABLE_CALIBRATION": ("enable_calibration", _as_bool),
        "WM_ENABLE_CROSS_STAFF": ("enable_cross_staff", _as_bool),
        "WM_ENABLE_MARKETPLACE": ("enable_marketplace", _as_bool),
        "WM_ENABLE_EVOLUTIONARY": ("enable_evolutionary", _as_bool),
        "WM_ENABLE_PLUGINS": ("enable_plugins", _as_bool),
    }
    for envvar, (field, caster) in mapping.items():
        if envvar in os.environ:
            out[field] = caster(os.environ[envvar])  # type: ignore[operator]
    return out


def _as_bool(v: str) -> bool:
    return v.lower() in {"1", "true", "yes", "on"}
