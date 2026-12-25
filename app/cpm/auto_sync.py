"""Server-side atomic CPM auto-synchronization executed on snapshot ingest."""
from __future__ import annotations

import json
import os
import uuid
from typing import Any

from .. import collaboration
from ..config import settings
from ..database import connection, now_iso, save_planning_state
from ..planning_delta import build_delta, state_hash
from ..production_area import area_available, area_database_path, production_area
from .config import CpmConfig, SUPPORTED_CPM_AREAS
from .models import CpmPistonSnapshotPayload
from .store import has_completed_auto_sync, is_latest_capture, record_auto_sync_run, turning_switch_evidence


_ACTOR_ID = "system:cpm-auto-sync"
_ACTOR_NAME = "CPM Otomatik Eşitleme"
_MAX_CAS_ATTEMPTS = 3


def _read_world_if_ready(area: str) -> dict[str, Any] | None:
    if not area_database_path(settings.database_path, area).is_file():
        return None
    with connection() as db:
        table = db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='planning_state'"
        ).fetchone()
        if table is None:
            return None
        row = db.execute("SELECT seed_json, updated_at FROM planning_state WHERE state_key='default'").fetchone()
        if row is None:
            return None
        seed = json.loads(row["seed_json"])
        return {
            "seed": seed,
            "updatedAt": row["updated_at"],
            "stateHash": state_hash(seed),
        }


def sync_planning_state_from_cpm_snapshot(
    config: CpmConfig,
    payload: CpmPistonSnapshotPayload,
    snapshot_id: str,
) -> dict[str, Any]:
    """Synchronize shared planning state deterministically right after a CPM snapshot ingest.

    Runs outside the ingest transaction so `/collector/ingest` never fails even if
    the operational DB is uninitialized or another writer wins a CAS race.
    """
    if not config.auto_sync_enabled:
        return {"status": "disabled", "appliedSteps": [], "worldRevision": None}
    if payload.area not in SUPPORTED_CPM_AREAS or not area_available(payload.area):
        return {"status": "skipped", "appliedSteps": [], "worldRevision": None}

    token = production_area.set(payload.area)
    last_revision: str | None = None
    try:
        snapshot_dict = payload.model_dump()
        snapshot_dict["snapshotId"] = snapshot_id
        pilot_mode = os.getenv("CPM_PILOT_MODE", "phase-1").strip().lower()

        for attempt in range(_MAX_CAS_ATTEMPTS):
            current = _read_world_if_ready(payload.area)
            if current is None:
                return {"status": "skipped", "appliedSteps": [], "worldRevision": None}
            last_revision = current["updatedAt"]

            if has_completed_auto_sync(config, payload.area, snapshot_id, current["updatedAt"]):
                return {
                    "status": "skipped",
                    "reason": "already-synced",
                    "appliedSteps": [],
                    "worldRevision": current["updatedAt"],
                }

            latest = is_latest_capture(config, payload.area, snapshot_id)
            evidence = turning_switch_evidence(config, current["seed"], snapshot_dict) if latest and payload.area == "torna" else []
            outcome = collaboration.run_domain(
                {
                    "action": "cpm-auto-sync",
                    "seed": current["seed"],
                    "snapshot": snapshot_dict,
                    "pilotMode": pilot_mode,
                    "latestCpmSnapshot": latest,
                    "turningSwitchEvidence": evidence,
                }
            )
            applied_steps = [str(step) for step in (outcome.get("appliedSteps") or [])]
            step_errors = [str(err) for err in (outcome.get("stepErrors") or [])]
            err_text = "; ".join(step_errors)[:500] or None

            if not outcome.get("changed"):
                record_auto_sync_run(
                    config,
                    payload.area,
                    snapshot_id=snapshot_id,
                    base_world_revision=current["updatedAt"],
                    result_world_revision=current["updatedAt"],
                    status="noop",
                    applied_steps=[],
                    error_message=err_text,
                )
                return {
                    "status": "noop",
                    "appliedSteps": [],
                    "worldRevision": current["updatedAt"],
                    **({"errorMessage": err_text} if err_text else {}),
                }

            with connection() as db:
                db.execute("BEGIN IMMEDIATE")
                row = db.execute("SELECT updated_at FROM planning_state WHERE state_key='default'").fetchone()
                if row is None:
                    return {"status": "skipped", "appliedSteps": [], "worldRevision": None}
                if row["updated_at"] != current["updatedAt"]:
                    continue

                db.execute(
                    "INSERT OR IGNORE INTO production_opening VALUES(?,?,?,?,?)",
                    (
                        "default",
                        now_iso(),
                        current["updatedAt"],
                        current["stateHash"],
                        json.dumps(current["seed"]),
                    ),
                )
                saved = save_planning_state(
                    outcome["seed"],
                    current["updatedAt"],
                    mode="operational",
                    actor_id=_ACTOR_ID,
                    actor_name=_ACTOR_NAME,
                    can_manage_settings=True,
                    flow_settings_version=1,
                    route_placement_version=1,
                    production_split_version=1,
                    process_wait_settings_version=1,
                    stock_planning_version=1,
                    monthly_planning_version=1,
                    internal_connection=db,
                )
                plan_neutral = bool(outcome.get("planNeutral", False))
                command_record = {
                    "kind": "cpmServerAutoSync",
                    "snapshotId": snapshot_id,
                    "appliedSteps": applied_steps,
                    "planNeutral": plan_neutral,
                    "args": [snapshot_id, applied_steps],
                }
                req_id = f"cpm-auto-sync:{snapshot_id}:{attempt}:{uuid.uuid4().hex[:8]}"
                delta = build_delta(current["seed"], saved["seed"])
                digest = state_hash(command_record)
                db.execute(
                    """
                    INSERT INTO production_commands(
                        id, actor_id, request_id, request_hash, kind, recorded_at,
                        base_revision, result_revision, command_json, changes_json
                    ) VALUES(?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        str(uuid.uuid4()),
                        _ACTOR_ID,
                        req_id,
                        digest,
                        "cpmServerAutoSync",
                        now_iso(),
                        current["updatedAt"],
                        saved["updatedAt"],
                        json.dumps(command_record),
                        json.dumps(delta),
                    ),
                )

            record_auto_sync_run(
                config,
                payload.area,
                snapshot_id=snapshot_id,
                base_world_revision=current["updatedAt"],
                result_world_revision=saved["updatedAt"],
                status="applied",
                applied_steps=applied_steps,
                error_message=err_text,
            )
            return {
                "status": "applied",
                "appliedSteps": applied_steps,
                "worldRevision": saved["updatedAt"],
                **({"errorMessage": err_text} if err_text else {}),
            }

        record_auto_sync_run(
            config,
            payload.area,
            snapshot_id=snapshot_id,
            base_world_revision=last_revision,
            result_world_revision=last_revision,
            status="conflict",
            applied_steps=[],
            error_message="Ortak plan eşzamanlı güncellendi; bir sonraki CPM döngüsünde yeniden denenecek.",
        )
        return {
            "status": "conflict",
            "appliedSteps": [],
            "worldRevision": last_revision,
        }
    except Exception as exc:
        err_msg = str(exc)[:500]
        try:
            record_auto_sync_run(
                config,
                payload.area,
                snapshot_id=snapshot_id,
                base_world_revision=last_revision,
                result_world_revision=last_revision,
                status="error",
                applied_steps=[],
                error_message=err_msg,
            )
        except Exception:
            pass
        return {
            "status": "error",
            "appliedSteps": [],
            "worldRevision": last_revision,
            "errorMessage": err_msg,
        }
    finally:
        production_area.reset(token)
