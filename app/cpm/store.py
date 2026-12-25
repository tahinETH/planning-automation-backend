"""Isolated SQLite storage for immutable CPM snapshots, attempts, heartbeats, and on-demand refresh requests.

Never touches either operational planning SQLite database.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
import re
import sqlite3
from typing import Any, Iterator
import uuid

from .alerts import notify_cpm_error, notify_cpm_recovered
from .config import CpmConfig, CpmError, SUPPORTED_CPM_AREAS, validate_store_path
from .models import (
    CpmCollectorFailurePayload,
    CpmCollectorHeartbeatPayload,
    CpmCycleTimeRow,
    CpmPistonSnapshotPayload,
)

REFRESH_DEDUPE_SECONDS = 120
REFRESH_EXPIRE_SECONDS = 300
COLLECTOR_ONLINE_SECONDS = 240  # Covers full multi-area SQL pulls without false offline flaps
MAX_RETAINED_SNAPSHOTS = 96  # ~24 hours at 15-min cadence
MAX_RETAINED_SYNC_RUNS = 200


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _now_iso() -> str:
    return _now_utc().isoformat()


def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _canonical_digest(payload: CpmPistonSnapshotPayload) -> str:
    params_dump = payload.parameters.model_dump()
    if not payload.parameters.routeSteps:
        params_dump.pop("routeSteps", None)
    core: dict[str, object] = {
        "schemaVersion": payload.schemaVersion,
        "area": payload.area,
        "company": payload.company,
        "capturedAt": payload.capturedAt,
        "rawMaterialScope": payload.rawMaterialScope,
        "rawMaterials": [r.model_dump() for r in payload.rawMaterials],
        "productStocks": [r.model_dump() for r in payload.productStocks],
        "workOrders": [r.model_dump() for r in payload.workOrders],
        "parameters": params_dump,
    }
    if payload.warehouseStocks is not None:
        core["warehouseStocks"] = [r.model_dump() for r in payload.warehouseStocks]
    if payload.machineStoppages:
        core["machineStoppages"] = [r.model_dump() for r in payload.machineStoppages]
    if payload.shiftRoster:
        core["shiftRoster"] = [r.model_dump() for r in payload.shiftRoster]
    if payload.callOffReleases:
        core["callOffReleases"] = [r.model_dump() for r in payload.callOffReleases]
    encoded = json.dumps(core, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _summary_counts(payload: CpmPistonSnapshotPayload) -> dict[str, int]:
    counts = {
        "rawMaterials": len(payload.rawMaterials),
        "productStocks": len(payload.productStocks),
        "workOrders": len(payload.workOrders),
        "bomWeights": len(payload.parameters.bomWeights),
        "cycleTimes": len(payload.parameters.cycleTimes),
        "resources": len(payload.parameters.resources),
    }
    if payload.parameters.routeSteps:
        counts["routeSteps"] = len(payload.parameters.routeSteps)
    if payload.warehouseStocks is not None:
        counts["warehouseStocks"] = len(payload.warehouseStocks)
    if payload.machineStoppages:
        counts["machineStoppages"] = len(payload.machineStoppages)
    if payload.shiftRoster:
        counts["shiftRoster"] = len(payload.shiftRoster)
    if payload.callOffReleases:
        counts["callOffReleases"] = len(payload.callOffReleases)
    return counts


def _init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS cpm_snapshots (
            id TEXT PRIMARY KEY,
            area TEXT NOT NULL,
            company TEXT NOT NULL,
            collector_id TEXT NOT NULL,
            trigger_kind TEXT NOT NULL,
            request_id TEXT,
            started_at TEXT NOT NULL,
            captured_at TEXT NOT NULL,
            ingested_at TEXT NOT NULL,
            content_sha256 TEXT NOT NULL,
            summary_json TEXT NOT NULL,
            payload_json TEXT NOT NULL
        );
        CREATE UNIQUE INDEX IF NOT EXISTS idx_cpm_snapshots_area_digest
            ON cpm_snapshots(area, content_sha256);
        CREATE INDEX IF NOT EXISTS idx_cpm_snapshots_area_ingested
            ON cpm_snapshots(area, ingested_at DESC);

        CREATE TABLE IF NOT EXISTS cpm_cycle_imports (area TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS cpm_cycle_history (
            area TEXT NOT NULL, product TEXT NOT NULL, machine TEXT NOT NULL,
            name TEXT NOT NULL, center TEXT NOT NULL, version TEXT NOT NULL,
            observed TEXT NOT NULL, last_seen TEXT NOT NULL, seconds REAL NOT NULL,
            previous REAL, PRIMARY KEY (area, product, machine, center, version, observed)
        );
        CREATE INDEX IF NOT EXISTS idx_cycle_recent ON cpm_cycle_history(area, observed DESC)
            WHERE previous IS NOT NULL;

        CREATE TABLE IF NOT EXISTS cpm_attempts (
            id TEXT PRIMARY KEY,
            area TEXT NOT NULL,
            recorded_at TEXT NOT NULL,
            trigger_kind TEXT NOT NULL,
            collector_id TEXT NOT NULL,
            status TEXT NOT NULL,
            error_code TEXT,
            error_message TEXT,
            snapshot_id TEXT,
            request_id TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_cpm_attempts_area_time
            ON cpm_attempts(area, recorded_at DESC);

        CREATE TABLE IF NOT EXISTS cpm_refresh_requests (
            id TEXT PRIMARY KEY,
            area TEXT NOT NULL,
            requested_by TEXT NOT NULL,
            requested_at TEXT NOT NULL,
            status TEXT NOT NULL,
            claimed_by TEXT,
            claimed_at TEXT,
            completed_at TEXT,
            snapshot_id TEXT,
            error_message TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_cpm_refresh_area_time
            ON cpm_refresh_requests(area, requested_at DESC);

        CREATE TABLE IF NOT EXISTS cpm_collector_heartbeats (
            collector_id TEXT NOT NULL,
            area TEXT NOT NULL,
            last_seen_at TEXT NOT NULL,
            vpn_connected INTEGER NOT NULL,
            interval_seconds INTEGER NOT NULL,
            next_scheduled_at TEXT,
            last_error TEXT,
            PRIMARY KEY (collector_id, area)
        );

        CREATE TABLE IF NOT EXISTS cpm_sync_runs (
            id TEXT PRIMARY KEY,
            area TEXT NOT NULL,
            snapshot_id TEXT,
            base_world_revision TEXT,
            result_world_revision TEXT,
            status TEXT NOT NULL,
            applied_steps_json TEXT NOT NULL,
            error_message TEXT,
            synced_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_cpm_sync_runs_area_time
            ON cpm_sync_runs(area, synced_at DESC);
        """
    )
    hb_cols = conn.execute("PRAGMA table_info(cpm_collector_heartbeats)").fetchall()
    area_col = next((col for col in hb_cols if col["name"] == "area"), None)
    if area_col is not None and area_col["pk"] == 0:
        conn.executescript(
            """
            CREATE TABLE cpm_collector_heartbeats_new (
                collector_id TEXT NOT NULL,
                area TEXT NOT NULL,
                last_seen_at TEXT NOT NULL,
                vpn_connected INTEGER NOT NULL,
                interval_seconds INTEGER NOT NULL,
                next_scheduled_at TEXT,
                last_error TEXT,
                PRIMARY KEY (collector_id, area)
            );
            INSERT INTO cpm_collector_heartbeats_new (
                collector_id, area, last_seen_at, vpn_connected, interval_seconds, next_scheduled_at, last_error
            )
            SELECT collector_id, area, last_seen_at, vpn_connected, interval_seconds, next_scheduled_at, last_error
            FROM cpm_collector_heartbeats;
            DROP TABLE cpm_collector_heartbeats;
            ALTER TABLE cpm_collector_heartbeats_new RENAME TO cpm_collector_heartbeats;
            """
        )


@contextmanager
def open_store(config: CpmConfig) -> Iterator[sqlite3.Connection]:
    validate_store_path(config.store_path)
    config.store_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(config.store_path.parent, 0o700)
    except OSError:
        pass
    conn = sqlite3.connect(str(config.store_path), timeout=5.0)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=5000")
        _init_schema(conn)
        try:
            os.chmod(config.store_path, 0o600)
        except OSError:
            pass
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _expire_stale_requests(conn: sqlite3.Connection, area: str, now: datetime) -> None:
    cutoff = (now - timedelta(seconds=REFRESH_EXPIRE_SECONDS)).isoformat()
    conn.execute(
        """
        UPDATE cpm_refresh_requests
        SET status = 'expired',
            completed_at = ?,
            error_message = COALESCE(error_message, 'Toplayıcı veya VPN yanıt vermediği için istek zaman aşımına uğradı.')
        WHERE area = ? AND status IN ('pending', 'claimed') AND requested_at < ?
        """,
        (now.isoformat(), area, cutoff),
    )


def _record_cycles(
    conn: sqlite3.Connection, area: str, captured_at: str, rows: list[CpmCycleTimeRow],
) -> None:
    captured = _parse_iso(captured_at)
    if not captured:
        return
    observed = captured.astimezone(timezone.utc).isoformat()
    groups: dict[tuple[str, ...], dict[float, str]] = {}
    for row in rows:
        key = (area, row.product, row.resourceCode, row.workCenterCode, row.version)
        if 0 < row.cycleSeconds < float("inf"):
            groups.setdefault(key, {})[row.cycleSeconds] = row.resourceName
    for key, readings in groups.items():
        if len(readings) != 1:
            continue  # Conflicting values in the same sample have no reliable order.
        seconds, name = next(iter(readings.items()))
        last = conn.execute(
            """SELECT rowid, last_seen, seconds FROM cpm_cycle_history WHERE
               area=? AND product=? AND machine=? AND center=? AND version=?
               ORDER BY observed DESC LIMIT 1""", key,
        ).fetchone()
        if last and observed <= last["last_seen"]:
            continue
        if last and last["seconds"] == seconds:
            conn.execute("UPDATE cpm_cycle_history SET last_seen=?, name=? WHERE rowid=?",
                         (observed, name, last["rowid"]))
        else:
            conn.execute(
                """INSERT INTO cpm_cycle_history
                   (area,product,machine,center,version,observed,last_seen,seconds,name,previous)
                   VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (*key, observed, observed, seconds, name, last["seconds"] if last else None),
            )


def _import_retained_cycles(conn: sqlite3.Connection, area: str) -> None:
    """Read retained samples once, before any new capture can rotate them out."""
    if conn.execute("SELECT 1 FROM cpm_cycle_imports WHERE area=?", (area,)).fetchone():
        return
    if not conn.execute("INSERT OR IGNORE INTO cpm_cycle_imports VALUES(?)", (area,)).rowcount:
        return
    for row in conn.execute(
        """SELECT captured_at, json_extract(payload_json, '$.parameters.cycleTimes') AS cycles
           FROM cpm_snapshots WHERE area=? ORDER BY julianday(captured_at), ingested_at""", (area,),
    ):
        if not row["cycles"]:
            continue
        samples = []
        for item in json.loads(row["cycles"]):
            try:
                samples.append(CpmCycleTimeRow.model_validate(item))
            except ValueError:
                continue  # An incompatible historical row cannot block future captures.
        _record_cycles(conn, area, row["captured_at"], samples)


def cycle_history(config: CpmConfig, area: str, product: str) -> dict[str, Any]:
    with open_store(config) as conn:
        _import_retained_cycles(conn, area)
        products = [r[0] for r in conn.execute(
            "SELECT DISTINCT product FROM cpm_cycle_history WHERE area=? ORDER BY product", (area,))]
        recent = [r[0] for r in conn.execute(
            """SELECT product FROM cpm_cycle_history WHERE area=? AND previous IS NOT NULL
               GROUP BY product ORDER BY MAX(observed) DESC, product LIMIT 20""", (area,))]
        selected = product if product else (recent[0] if recent else (products[0] if products else ""))
        rows = conn.execute(
            """SELECT machine,name,center,version,observed,last_seen,seconds,previous FROM cpm_cycle_history
               WHERE area=? AND product=? ORDER BY observed, machine, center, version""", (area, selected),
        ).fetchall() if selected else []
        changes = conn.execute(
            """SELECT product,machine,name,center,version,observed,last_seen,seconds,previous
               FROM cpm_cycle_history
               WHERE area=? AND previous IS NOT NULL
               ORDER BY observed DESC, product, machine, center, version
               LIMIT 200""", (area,),
        ).fetchall()
        return {
            "area": area,
            "product": selected,
            "products": products,
            "recent": recent,
            "rows": [dict(r) for r in rows],
            "changes": [dict(r) for r in changes],
        }


def ingest_snapshot(config: CpmConfig, payload: CpmPistonSnapshotPayload) -> dict[str, Any]:
    now_str = _now_iso()
    digest = _canonical_digest(payload)
    summary = _summary_counts(payload)
    payload_str = json.dumps(payload.model_dump(), ensure_ascii=False, separators=(",", ":"))
    summary_str = json.dumps(summary, ensure_ascii=False, separators=(",", ":"))

    with open_store(config) as conn:
        _import_retained_cycles(conn, payload.area)
        existing = conn.execute(
            "SELECT id, ingested_at, captured_at FROM cpm_snapshots WHERE area = ? AND content_sha256 = ?",
            (payload.area, digest),
        ).fetchone()
        if existing is not None:
            snapshot_id = existing["id"]
            deduplicated = True
            ingested_at = existing["ingested_at"]
        else:
            snapshot_id = str(uuid.uuid4())
            deduplicated = False
            ingested_at = now_str
            conn.execute(
                """
                INSERT INTO cpm_snapshots (
                    id, area, company, collector_id, trigger_kind, request_id,
                    started_at, captured_at, ingested_at, content_sha256, summary_json, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    snapshot_id,
                    payload.area,
                    payload.company,
                    payload.collectorId,
                    payload.triggerKind,
                    payload.requestId,
                    payload.startedAt,
                    payload.capturedAt,
                    ingested_at,
                    digest,
                    summary_str,
                    payload_str,
                ),
            )
            _record_cycles(conn, payload.area, payload.capturedAt, payload.parameters.cycleTimes)
            # Prune snapshots beyond bounded retention while always keeping newest rows.
            conn.execute(
                """
                DELETE FROM cpm_snapshots
                WHERE area = ? AND id NOT IN (
                    SELECT id FROM cpm_snapshots WHERE area = ? ORDER BY ingested_at DESC LIMIT ?
                )
                """,
                (payload.area, payload.area, MAX_RETAINED_SNAPSHOTS),
            )

        attempt_id = str(uuid.uuid4())
        conn.execute(
            """
            INSERT INTO cpm_attempts (
                id, area, recorded_at, trigger_kind, collector_id, status,
                error_code, error_message, snapshot_id, request_id
            ) VALUES (?, ?, ?, ?, ?, 'succeeded', NULL, NULL, ?, ?)
            """,
            (
                attempt_id,
                payload.area,
                now_str,
                payload.triggerKind,
                payload.collectorId,
                snapshot_id,
                payload.requestId,
            ),
        )

        # Complete matching or older pending/claimed refresh requests for this area.
        if payload.requestId:
            conn.execute(
                """
                UPDATE cpm_refresh_requests
                SET status = 'completed', completed_at = ?, snapshot_id = ?, error_message = NULL
                WHERE area = ? AND (id = ? OR status IN ('pending', 'claimed'))
                """,
                (now_str, snapshot_id, payload.area, payload.requestId),
            )
        else:
            conn.execute(
                """
                UPDATE cpm_refresh_requests
                SET status = 'completed', completed_at = ?, snapshot_id = ?, error_message = NULL
                WHERE area = ? AND status IN ('pending', 'claimed')
                """,
                (now_str, snapshot_id, payload.area),
            )

        # Refresh existing daemon heartbeat timestamp when a snapshot upload succeeds.
        conn.execute(
            """
            UPDATE cpm_collector_heartbeats
            SET last_seen_at = ?, vpn_connected = 1, last_error = NULL
            WHERE collector_id = ? AND area = ?
            """,
            (now_str, payload.collectorId, payload.area),
        )

        notify_cpm_recovered(config, conn, payload.area, captured_at=payload.capturedAt)

    return {
        "snapshotId": snapshot_id,
        "attemptId": attempt_id,
        "deduplicated": deduplicated,
        "capturedAt": payload.capturedAt,
        "ingestedAt": ingested_at,
        "contentSha256": digest,
        "counts": summary,
    }


def record_failure(config: CpmConfig, failure: CpmCollectorFailurePayload) -> dict[str, Any]:
    now_str = _now_iso()
    attempt_id = str(uuid.uuid4())
    with open_store(config) as conn:
        conn.execute(
            """
            INSERT INTO cpm_attempts (
                id, area, recorded_at, trigger_kind, collector_id, status,
                error_code, error_message, snapshot_id, request_id
            ) VALUES (?, ?, ?, ?, ?, 'failed', ?, ?, NULL, ?)
            """,
            (
                attempt_id,
                failure.area,
                now_str,
                failure.triggerKind,
                failure.collectorId,
                failure.errorCode,
                failure.errorMessage,
                failure.requestId,
            ),
        )
        if failure.requestId:
            conn.execute(
                """
                UPDATE cpm_refresh_requests
                SET status = 'failed', completed_at = ?, error_message = ?
                WHERE id = ? AND area = ?
                """,
                (now_str, failure.errorMessage, failure.requestId, failure.area),
            )
        trigger_label = (
            "Anlık yenileme (CPM'den Güncelle)"
            if failure.triggerKind == "on-demand"
            else "15 dk otomatik çekim"
        )
        notify_cpm_error(
            config,
            conn,
            failure.area,
            trigger_label=trigger_label,
            error_code=failure.errorCode,
            error_message=failure.errorMessage,
        )
    return {"attemptId": attempt_id, "recordedAt": now_str, "status": "failed"}


def create_refresh_request(config: CpmConfig, area: str, requested_by: str) -> dict[str, Any]:
    now = _now_utc()
    now_str = now.isoformat()
    dedupe_cutoff = (now - timedelta(seconds=REFRESH_DEDUPE_SECONDS)).isoformat()
    failure_error: CpmError | None = None

    with open_store(config) as conn:
        _expire_stale_requests(conn, area, now)
        collector = _collector_status(conn, area, now)
        if not collector["online"]:
            failure_error = CpmError(
                "collector-offline",
                "CPM toplayıcısı şu an çevrimdışı — taze veri çekilemedi. Son başarılı CPM verisi korunuyor.",
                status_code=503,
            )
        elif not collector["vpnConnected"]:
            failure_error = CpmError(
                "vpn-disconnected",
                "CPM toplayıcısında SELSA VPN kapalı — taze veri çekilemedi. Son başarılı CPM verisi korunuyor.",
                status_code=503,
            )

        if failure_error is not None:
            conn.execute(
                """
                INSERT INTO cpm_attempts (
                    id, area, recorded_at, trigger_kind, collector_id, status,
                    error_code, error_message, snapshot_id, request_id
                ) VALUES (?, ?, ?, 'on-demand', ?, 'failed', ?, ?, NULL, NULL)
                """,
                (
                    str(uuid.uuid4()),
                    area,
                    now_str,
                    collector["collectorId"] or "unavailable",
                    failure_error.code,
                    failure_error.message,
                ),
            )
            notify_cpm_error(
                config,
                conn,
                area,
                trigger_label="Anlık yenileme (CPM'den Güncelle)",
                error_code=failure_error.code,
                error_message=failure_error.message,
            )
        else:
            existing = conn.execute(
                """
                SELECT id, requested_at, status, claimed_by, claimed_at
                FROM cpm_refresh_requests
                WHERE area = ? AND status IN ('pending', 'claimed') AND requested_at >= ?
                ORDER BY requested_at DESC LIMIT 1
                """,
                (area, dedupe_cutoff),
            ).fetchone()
            if existing is not None:
                request_row = dict(existing)
                deduplicated = True
            else:
                req_id = str(uuid.uuid4())
                conn.execute(
                    """
                    INSERT INTO cpm_refresh_requests (
                        id, area, requested_by, requested_at, status
                    ) VALUES (?, ?, ?, ?, 'pending')
                    """,
                    (req_id, area, requested_by, now_str),
                )
                request_row = {
                    "id": req_id,
                    "requested_at": now_str,
                    "status": "pending",
                    "claimed_by": None,
                    "claimed_at": None,
                }
                deduplicated = False

    if failure_error is not None:
        raise failure_error

    return {
        "requestId": request_row["id"],
        "status": request_row["status"],
        "requestedAt": request_row["requested_at"],
        "deduplicated": deduplicated,
        "collectorOnline": collector["online"],
        "vpnConnected": collector["vpnConnected"],
    }


def record_heartbeat(config: CpmConfig, hb: CpmCollectorHeartbeatPayload) -> dict[str, Any]:
    now = _now_utc()
    now_str = now.isoformat()
    pending_request = None

    with open_store(config) as conn:
        _expire_stale_requests(conn, hb.area, now)
        conn.execute(
            """
            INSERT INTO cpm_collector_heartbeats (
                collector_id, area, last_seen_at, vpn_connected, interval_seconds, next_scheduled_at, last_error
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(collector_id, area) DO UPDATE SET
                last_seen_at = excluded.last_seen_at,
                vpn_connected = excluded.vpn_connected,
                interval_seconds = excluded.interval_seconds,
                next_scheduled_at = excluded.next_scheduled_at,
                last_error = excluded.last_error
            """,
            (
                hb.collectorId,
                hb.area,
                now_str,
                1 if hb.vpnConnected else 0,
                hb.intervalSeconds,
                hb.nextScheduledAt,
                hb.lastError,
            ),
        )
        if hb.vpnConnected:
            row = conn.execute(
                """
                SELECT id, requested_at, requested_by
                FROM cpm_refresh_requests
                WHERE area = ? AND status = 'pending'
                ORDER BY requested_at ASC LIMIT 1
                """,
                (hb.area,),
            ).fetchone()
            if row is not None:
                conn.execute(
                    """
                    UPDATE cpm_refresh_requests
                    SET status = 'claimed', claimed_by = ?, claimed_at = ?
                    WHERE id = ?
                    """,
                    (hb.collectorId, now_str, row["id"]),
                )
                pending_request = {
                    "requestId": row["id"],
                    "requestedAt": row["requested_at"],
                    "requestedBy": row["requested_by"],
                }

    return {
        "ok": True,
        "serverTime": now_str,
        "refreshIntervalSeconds": config.refresh_interval_seconds,
        "pendingRequest": pending_request,
    }


def _collector_status(conn: sqlite3.Connection, area: str, now: datetime) -> dict[str, Any]:
    rows = conn.execute(
        """
        SELECT collector_id, last_seen_at, vpn_connected, interval_seconds, next_scheduled_at, last_error
        FROM cpm_collector_heartbeats
        WHERE area = ?
        ORDER BY last_seen_at DESC
        """,
        (area,),
    ).fetchall()
    if not rows:
        return {
            "online": False,
            "vpnConnected": False,
            "collectorId": None,
            "lastSeenAt": None,
            "intervalSeconds": None,
            "nextScheduledAt": None,
            "lastError": None,
        }

    # Prefer an online collector with an active SQL/LAN/VPN connection so a stale or
    # VPN-disconnected secondary collector cannot hijack status or block on-demand refresh.
    chosen = None
    chosen_online = False
    for row in rows:
        seen_dt = _parse_iso(row["last_seen_at"])
        online = bool(seen_dt and (now - seen_dt).total_seconds() <= COLLECTOR_ONLINE_SECONDS)
        if online and bool(row["vpn_connected"]):
            chosen = row
            chosen_online = True
            break
    if chosen is None:
        for row in rows:
            seen_dt = _parse_iso(row["last_seen_at"])
            online = bool(seen_dt and (now - seen_dt).total_seconds() <= COLLECTOR_ONLINE_SECONDS)
            if online:
                chosen = row
                chosen_online = True
                break
    if chosen is None:
        chosen = rows[0]
        chosen_online = False

    return {
        "online": chosen_online,
        "vpnConnected": bool(chosen["vpn_connected"]) and chosen_online,
        "collectorId": chosen["collector_id"],
        "lastSeenAt": chosen["last_seen_at"],
        "intervalSeconds": chosen["interval_seconds"],
        "nextScheduledAt": chosen["next_scheduled_at"],
        "lastError": chosen["last_error"],
    }


def _last_auto_sync_run(conn: sqlite3.Connection, area: str) -> dict[str, Any] | None:
    row = conn.execute(
        """
        SELECT snapshot_id, status, applied_steps_json, result_world_revision, synced_at, error_message
        FROM cpm_sync_runs
        WHERE area = ?
        ORDER BY synced_at DESC LIMIT 1
        """,
        (area,),
    ).fetchone()
    if row is None:
        return None
    return {
        "snapshotId": row["snapshot_id"],
        "status": row["status"],
        "appliedSteps": json.loads(row["applied_steps_json"] or "[]"),
        "worldRevision": row["result_world_revision"],
        "syncedAt": row["synced_at"],
        "errorMessage": row["error_message"],
    }


def has_completed_auto_sync(
    config: CpmConfig,
    area: str,
    snapshot_id: str,
    current_world_revision: str,
) -> bool:
    if not snapshot_id or not current_world_revision:
        return False
    with open_store(config) as conn:
        row = conn.execute(
            """
            SELECT 1 FROM cpm_sync_runs
            WHERE area = ? AND snapshot_id = ? AND status IN ('applied', 'noop') AND result_world_revision = ?
            LIMIT 1
            """,
            (area, snapshot_id, current_world_revision),
        ).fetchone()
        return row is not None


def record_auto_sync_run(
    config: CpmConfig,
    area: str,
    *,
    snapshot_id: str | None,
    base_world_revision: str | None,
    result_world_revision: str | None,
    status: str,
    applied_steps: list[str],
    error_message: str | None = None,
) -> dict[str, Any]:
    synced_at = _now_iso()
    run_id = str(uuid.uuid4())
    with open_store(config) as conn:
        conn.execute(
            """
            INSERT INTO cpm_sync_runs (
                id, area, snapshot_id, base_world_revision, result_world_revision,
                status, applied_steps_json, error_message, synced_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                area,
                snapshot_id,
                base_world_revision,
                result_world_revision,
                status,
                json.dumps(list(applied_steps), ensure_ascii=False),
                error_message,
                synced_at,
            ),
        )
        conn.execute(
            """
            DELETE FROM cpm_sync_runs
            WHERE area = ? AND id NOT IN (
                SELECT id FROM cpm_sync_runs WHERE area = ? ORDER BY synced_at DESC LIMIT ?
            )
            """,
            (area, area, MAX_RETAINED_SYNC_RUNS),
        )
    return {
        "id": run_id,
        "snapshotId": snapshot_id,
        "status": status,
        "appliedSteps": list(applied_steps),
        "worldRevision": result_world_revision,
        "syncedAt": synced_at,
        "errorMessage": error_message,
    }


def get_status(config: CpmConfig, area: str) -> dict[str, Any]:
    now = _now_utc()
    supported = area in SUPPORTED_CPM_AREAS
    if not supported:
        return {
            "enabled": True,
            "area": area,
            "supported": False,
            "refreshIntervalSeconds": config.refresh_interval_seconds,
            "lastSnapshot": None,
            "lastAttempt": None,
            "activeRequest": None,
            "collector": {
                "online": False,
                "vpnConnected": False,
                "collectorId": None,
                "lastSeenAt": None,
                "intervalSeconds": None,
                "nextScheduledAt": None,
                "lastError": None,
            },
            "serverAutoSync": False,
            "lastAutoSync": None,
        }

    with open_store(config) as conn:
        _expire_stale_requests(conn, area, now)
        snap = conn.execute(
            """
            SELECT id, company, collector_id, trigger_kind, started_at, captured_at, ingested_at, content_sha256, summary_json
            FROM cpm_snapshots
            WHERE area = ?
            ORDER BY ingested_at DESC LIMIT 1
            """,
            (area,),
        ).fetchone()
        attempt = conn.execute(
            """
            SELECT id, recorded_at, trigger_kind, collector_id, status, error_code, error_message, snapshot_id
            FROM cpm_attempts
            WHERE area = ?
            ORDER BY recorded_at DESC LIMIT 1
            """,
            (area,),
        ).fetchone()
        req = conn.execute(
            """
            SELECT id, requested_at, status, claimed_by, claimed_at, completed_at, snapshot_id, error_message
            FROM cpm_refresh_requests
            WHERE area = ?
            ORDER BY requested_at DESC LIMIT 1
            """,
            (area,),
        ).fetchone()
        collector = _collector_status(conn, area, now)
        last_auto_sync = _last_auto_sync_run(conn, area)

    last_snapshot = None
    if snap is not None:
        captured_dt = _parse_iso(snap["captured_at"])
        age_seconds = max(0, int((now - captured_dt).total_seconds())) if captured_dt else None
        last_snapshot = {
            "snapshotId": snap["id"],
            "company": snap["company"],
            "collectorId": snap["collector_id"],
            "triggerKind": snap["trigger_kind"],
            "startedAt": snap["started_at"],
            "capturedAt": snap["captured_at"],
            "ingestedAt": snap["ingested_at"],
            "ageSeconds": age_seconds,
            "stale": bool(age_seconds is not None and age_seconds > config.refresh_interval_seconds * 2),
            "contentSha256": snap["content_sha256"],
            "counts": json.loads(snap["summary_json"]),
        }

    last_attempt = (
        {
            "attemptId": attempt["id"],
            "recordedAt": attempt["recorded_at"],
            "triggerKind": attempt["trigger_kind"],
            "collectorId": attempt["collector_id"],
            "status": attempt["status"],
            "errorCode": attempt["error_code"],
            "errorMessage": attempt["error_message"],
            "snapshotId": attempt["snapshot_id"],
        }
        if attempt is not None
        else None
    )

    active_request = (
        {
            "requestId": req["id"],
            "requestedAt": req["requested_at"],
            "status": req["status"],
            "claimedBy": req["claimed_by"],
            "claimedAt": req["claimed_at"],
            "completedAt": req["completed_at"],
            "snapshotId": req["snapshot_id"],
            "errorMessage": req["error_message"],
        }
        if req is not None
        else None
    )

    return {
        "enabled": True,
        "area": area,
        "supported": True,
        "refreshIntervalSeconds": config.refresh_interval_seconds,
        "lastSnapshot": last_snapshot,
        "lastAttempt": last_attempt,
        "activeRequest": active_request,
        "collector": collector,
        "serverAutoSync": bool(config.auto_sync_enabled),
        "lastAutoSync": last_auto_sync,
    }


def is_latest_capture(config: CpmConfig, area: str, snapshot_id: str) -> bool:
    """A delayed collector retry must not roll rates or final counts back."""
    with open_store(config) as conn:
        row = conn.execute(
            """SELECT id, julianday(captured_at) AS captured FROM cpm_snapshots
               WHERE area = ? ORDER BY captured DESC, rowid DESC LIMIT 1""",
            (area,),
        ).fetchone()
    return bool(row and row["captured"] is not None and row["id"] == snapshot_id)


def get_latest_snapshot(config: CpmConfig, area: str) -> dict[str, Any]:
    status = get_status(config, area)
    if not status["supported"]:
        return {"status": status, "snapshot": None}
    with open_store(config) as conn:
        row = conn.execute(
            """
            SELECT id, ingested_at, content_sha256, payload_json
            FROM cpm_snapshots
            WHERE area = ?
            ORDER BY ingested_at DESC LIMIT 1
            """,
            (area,),
        ).fetchone()
    if row is None:
        return {"status": status, "snapshot": None}
    payload = json.loads(row["payload_json"])
    payload["snapshotId"] = row["id"]
    payload["ingestedAt"] = row["ingested_at"]
    payload["contentSha256"] = row["content_sha256"]
    return {"status": status, "snapshot": payload}


def turning_switch_evidence(config: CpmConfig, seed: dict[str, Any], snapshot: dict[str, Any]) -> list[dict[str, Any]]:
    """Read the applied automatic switch and its predecessor. No guessed baseline."""
    history = {h.get("id"): h for h in (seed.get("productionHistory") or [])}
    candidates = []
    for item in seed.get("productionInterruptions") or []:
        if (item.get("kind") != "interruption" or item.get("process") != "turning"
                or not item.get("resumedAt") or item.get("completedAt") or item.get("cpmReversalAt") or not item.get("producedQuantity")):
            continue
        pid, order = item["id"], item.get("workOrder")
        row = history.get("history-" + pid)
        if not row or row.get("sourceBatchId") != "output-" + pid or row.get("workOrder") != order:
            continue
        other = item.get("cpmSwitchTo")
        if not other:
            # Older automatic events recorded the destination only in this template.
            match = re.fullmatch(r"CPM’de (320-\d+) \([^)]+\) başladığı için (320-\d+) \(%[0-9.,]+\) otomatik yarım bırakıldı",
                                 item.get("reason") or "")
            if not match or match[2] != order:
                continue
            other = match[1]
        if (other != order and row.get("archivedAt") and any(
                (machine.get("currentJob") or {}).get("interruptionId") == pid
                for machine in seed.get("machines", []))):
            candidates.append((pid, order, other, row["archivedAt"]))
    if not candidates:
        return []
    result = []
    with open_store(config) as conn:
        for pid, order, other, at in candidates[-17:]:
            # The command must have been committed by automatic sync. A manual
            # interruption with the same text must never supply its own proof.
            switches = conn.execute(
                """SELECT s.id,s.captured_at,s.collector_id,s.company FROM cpm_sync_runs r
                   JOIN cpm_snapshots s ON s.id=r.snapshot_id AND s.area=r.area
                   WHERE r.area='torna' AND r.status='applied'
                     AND julianday(r.result_world_revision) BETWEEN julianday(?) AND julianday(?,'+60 seconds')
                     AND julianday(s.captured_at) <= julianday(?)
                     AND EXISTS (SELECT 1 FROM json_each(r.applied_steps_json) WHERE value='turning-lifecycle')
                   LIMIT 2""", (at, at, at)).fetchall()
            if len(switches) != 1:
                continue
            switch = switches[0]
            if switch["company"] != snapshot.get("company") or switch["collector_id"] != snapshot.get("collectorId"):
                continue
            prior = conn.execute(
                """SELECT id,captured_at,collector_id,company FROM cpm_snapshots
                   WHERE area='torna' AND julianday(captured_at) <= julianday(?)
                   ORDER BY julianday(captured_at) DESC, rowid DESC LIMIT 3""", (switch["captured_at"],)).fetchall()
            if (len(prior) < 2 or prior[0]["id"] != switch["id"]
                    or len({r["captured_at"] for r in prior}) != len(prior)
                    or prior[1]["company"] != switch["company"] or prior[1]["collector_id"] != switch["collector_id"]):
                continue
            frames = []
            for frame in [prior[1], switch]:
                raw = conn.execute("SELECT payload_json FROM cpm_snapshots WHERE id=?", (frame["id"],)).fetchone()
                if raw is None:
                    break
                orders = [w for w in json.loads(raw[0])["workOrders"] if w.get("uretimNo") in (order, other)]
                if len(orders) != 2 or {w["uretimNo"] for w in orders} != {order, other}:
                    break
                frames.append({"capturedAt": frame["captured_at"], "workOrders": orders})
            if len(frames) == 2:
                result.append({"pauseId": pid, "other": other, "before": frames[0], "during": frames[1]})
    return result
