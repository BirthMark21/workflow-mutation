"""SqliteWorkflowRepository — reads matebackend's workflows.db (READ-ONLY).

Implements application.ports.repositories.WorkflowRepository.

Uses SQLite URI form `?mode=ro` plus `PRAGMA query_only=ON` to enforce
read-only at two layers. Translates infrastructure errors into domain
exceptions before returning.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.exceptions.workflow_not_found import WorkflowNotFound
from workflow_mutation.domain.value_objects.step import Step
from workflow_mutation.domain.value_objects.trigger import Trigger


class SqliteWorkflowRepository:
    """Read-only SQLite adapter for matebackend workflows.db."""

    def __init__(self, db_path: str | Path) -> None:
        # Defer the existence check to the first read. This lets audit-only
        # commands (verify-chain, get-provenance, lineage) build the app
        # without touching workflows.db.
        self._db_path = Path(db_path)

    def _open(self) -> sqlite3.Connection:
        if not self._db_path.exists():
            raise FileNotFoundError(
                f"matebackend workflows.db not found: {self._db_path}"
            )
        uri = f"file:{self._db_path}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=60)
        conn.execute("PRAGMA query_only=ON")
        conn.row_factory = sqlite3.Row
        return conn

    def get(self, workflow_id: str) -> Workflow:
        conn = self._open()
        try:
            row = conn.execute(
                """
                SELECT
                    id, name, intent, steps_json, trigger, source_user,
                    avg_duration_seconds, workflow_occurrence_dates,
                    consolidation_note
                FROM workflows WHERE id = ? LIMIT 1
                """,
                (workflow_id,),
            ).fetchone()
            if row is None:
                raise WorkflowNotFound(workflow_id)
            return _row_to_workflow(row)
        finally:
            conn.close()

    def exists(self, workflow_id: str) -> bool:
        conn = self._open()
        try:
            row = conn.execute(
                "SELECT 1 FROM workflows WHERE id = ? LIMIT 1", (workflow_id,)
            ).fetchone()
            return row is not None
        finally:
            conn.close()

    def list_ids(self, *, limit: int | None = None) -> list[str]:
        conn = self._open()
        try:
            if limit is not None:
                rows = conn.execute(
                    "SELECT id FROM workflows ORDER BY id LIMIT ?", (limit,)
                ).fetchall()
            else:
                rows = conn.execute("SELECT id FROM workflows ORDER BY id").fetchall()
            return [str(r[0]) for r in rows]
        finally:
            conn.close()


# --- row → IR translation ---


_ACTION_VALUES = {
    "click", "type", "navigate", "scroll", "drag", "select",
    "api_call", "decision", "wait", "notify", "guard",
    "form_fill", "batch_op", "subroutine_call",
    "watch", "parse", "verify",
}


def _domain_of(target: str | None) -> str | None:
    if not target:
        return None
    t = target
    if "://" in t:
        t = t.split("://", 1)[1]
    return t.split("/", 1)[0] if "/" in t else t


def _infer_app_family(domain: str | None, app_hint: str | None) -> str:
    d = (domain or "").lower()
    a = (app_hint or "").lower()
    if any(k in a for k in ("gmail", "mail")) or any(k in d for k in ("gmail", "outlook", "mail")):
        return "email"
    if any(k in a for k in ("sheets", "excel")) or any(k in d for k in ("sheets.google", "excel", "spreadsheet")):
        return "spreadsheet"
    if any(k in a for k in ("docs", "word")) or any(k in d for k in ("docs.google", "word")):
        return "browser"
    if any(k in a for k in ("telegram", "slack", "discord")) or any(k in d for k in ("telegram", "slack", "chat", "discord")):
        return "chat"
    if "calendar" in a or "calendar" in d:
        return "calendar"
    if "youtube" in d or "video" in d or "video" in a:
        return "video"
    if any(k in a for k in ("vscode", "intellij", "pycharm", "code")) or "ide" in a:
        return "ide"
    if any(k in a for k in ("brave", "chrome", "firefox", "safari", "browser", "edge")):
        return "browser"
    if d:
        return "browser"
    return "unknown"


_PDD_ACTION_KEYWORDS = (
    ("navigate", "navigate"),
    ("go to", "navigate"),
    ("open", "navigate"),
    ("type", "type"),
    ("enter", "type"),
    ("fill", "type"),
    ("input", "type"),
    ("scroll", "scroll"),
    ("select", "select"),
    ("api", "api_call"),
    ("request", "api_call"),
    ("post ", "api_call"),
    ("get ", "api_call"),
    ("call", "api_call"),
    ("wait", "wait"),
    ("verify", "verify"),
    ("check", "verify"),
    ("parse", "parse"),
)


def _infer_action_type_from_text(instruction: str | None, element_desc: str | None) -> str:
    """Best-effort action_type inference from PDDStep human text."""
    text = ((instruction or "") + " " + (element_desc or "")).lower()
    for keyword, action in _PDD_ACTION_KEYWORDS:
        if keyword in text:
            return action
    return "click"


def _looks_like_cron(s: str) -> bool:
    if not s:
        return False
    parts = s.strip().split()
    if len(parts) != 5:
        return False
    return all(
        p.replace("*", "").replace("/", "").replace(",", "").replace("-", "").isdigit()
        or p == "*"
        for p in parts
    )


def _int_or_none(v: Any) -> int | None:
    try:
        return int(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def _row_to_workflow(row: sqlite3.Row) -> Workflow:
    name = str(row["name"] or row["id"])
    goal = (str(row["intent"] or "").strip() or name)
    source_user = str(row["source_user"] or "")

    raw_steps = row["steps_json"] or "[]"
    try:
        parsed_steps: list[dict[str, Any]] = json.loads(raw_steps)
    except (json.JSONDecodeError, TypeError):
        parsed_steps = []

    steps: list[Step] = []
    for i, sj in enumerate(parsed_steps):
        sd = sj if isinstance(sj, dict) else {}
        sid = str(sd.get("id") or f"st-{i:04d}")
        raw_action = str(sd.get("action_type") or sd.get("action") or "click")
        instruction = sd.get("instruction")
        element_desc = sd.get("element_description")

        # PDD steps come in with action_type='PDDStep' — infer real action from text.
        if raw_action in _ACTION_VALUES:
            action = raw_action
        else:
            action = _infer_action_type_from_text(instruction, element_desc)

        # element_description is often a URL when present.
        target = (
            sd.get("target")
            or sd.get("url")
            or sd.get("selector")
            or (element_desc if isinstance(element_desc, str) and "://" in (element_desc or "") else None)
        )
        domain = _domain_of(target if isinstance(target, str) else None)
        app_hint = sd.get("app_family") or sd.get("app") or sd.get("app_name")

        # Duration: prefer explicit duration_ms, else convert avg_step_duration_seconds.
        dur_ms = _int_or_none(sd.get("duration_ms"))
        if dur_ms is None:
            secs = sd.get("avg_step_duration_seconds")
            if isinstance(secs, (int, float)):
                dur_ms = int(secs * 1000)

        steps.append(
            Step(
                id=sid,
                action_type=action,  # type: ignore[arg-type]
                target=str(target) if target else None,
                domain=domain,
                app_family=_infer_app_family(domain, app_hint),  # type: ignore[arg-type]
                duration_observed_ms=dur_ms,
                preceded_by_idle=bool(sd.get("preceded_by_idle", False)),
                caused_state_change=bool(sd.get("caused_state_change", True)),
                is_destructive=bool(sd.get("is_destructive", False)),
                confidence=float(sd.get("confidence", 1.0)),
                rationale=instruction or sd.get("rationale"),
            )
        )

    trigger_text = row["trigger"] or ""
    if _looks_like_cron(trigger_text):
        trigger = Trigger(kind="cron", expression=trigger_text)
    else:
        # matebackend's `trigger` field is human-readable rationale, not a
        # cron expression. We default to manual and let `infer_trigger` enrich.
        trigger = Trigger(kind="manual", rationale=trigger_text or None)

    # workflow_occurrence_dates is a JSON array in matebackend (`["2026-05-25", ...]`);
    # the InferTrigger enricher reads a comma-separated string.
    occ_raw = row["workflow_occurrence_dates"]
    if isinstance(occ_raw, str) and occ_raw.startswith("["):
        try:
            occ_list = json.loads(occ_raw)
            occ_csv = ",".join(str(d) for d in occ_list) if isinstance(occ_list, list) else occ_raw
        except json.JSONDecodeError:
            occ_csv = occ_raw
    else:
        occ_csv = occ_raw or ""

    metadata: dict[str, Any] = {
        "avg_duration_seconds": row["avg_duration_seconds"],
        "step_count": len(steps),
        "workflow_occurrence_dates": occ_csv,
        "consolidation_note": row["consolidation_note"],
    }

    return Workflow(
        id=str(row["id"]),
        name=name,
        goal=goal,
        source_user=source_user,
        source_pdd_id=None,
        trigger=trigger,
        parameters=(),
        steps=tuple(steps),
        edges=(),
        output_spec=(),
        effect_set=(),
        metadata=metadata,
    )
