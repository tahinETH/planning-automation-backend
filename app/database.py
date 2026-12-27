from __future__ import annotations
from .stock_planning import uses_stock_planning, validate_stock_planning
from .flow_settings import validate_flow_settings

from .product_weights import initial_product_weights, preserve_missing_weights, validate_product_weights
from .raw_materials import initial_raw_material_settings, validate_raw_material_settings

import hashlib
import logging
import re
from functools import wraps
from inspect import signature
from contextvars import ContextVar
from .turning_queue_identity import reconcile_turning_seed, inspect_turning_queue, assert_turning_identity_transition, repair_turning_identity

import json
import sqlite3
import uuid
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .config import settings
from .planning_delta import apply_delta, build_delta, state_hash
from .production_area import area_database_path, production_area, validate_seed_area
from .shared_holidays import HolidayLink, begin_linked, changes_holidays, link_areas, publish_holidays, same_holidays, stored_holidays


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def connection(*, shared: bool = False, path_override: Path | None = None) -> Iterator[sqlite3.Connection]:
    if path_override is not None:
        path = path_override
    else:
        path = settings.database_path if shared else area_database_path(settings.database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.execute("PRAGMA busy_timeout = 5000")
    db.execute("PRAGMA synchronous = FULL")
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


_planning_audit = ContextVar("planning_audit", default=None)
_AUDIT_COLLECTIONS = ("machines", "orders", "manualBatches", "savedBatches", "productionHistory", "wipLots", "wipMovements", "productionInterruptions", "productionCancellations", "processCurrentJobs", "processOperationOverrides", "planningEvents")


def planning_correlation_id(value: str | None) -> str:
    """Bound untrusted identifiers; never retain arbitrary header content."""
    return value if value and re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", value) else ""


def _audit_changes(before, after):
    # Counts only: records may contain private notes or business payloads.
    result = {}
    for field in _AUDIT_COLLECTIONS:
        old, new = (before or {}).get(field, []), (after or {}).get(field, [])
        if old != new:
            result[field] = {"before": len(old) if isinstance(old, list) else None,
                             "after": len(new) if isinstance(new, list) else None}
    return result


def _insert_planning_audit(db, audit, schema="main"):
    db.execute(f"INSERT INTO {schema}.planning_write_audit(id,created_at,metadata_json) VALUES(?,?,?)",
               (str(uuid.uuid4()), now_iso(), json.dumps(audit, ensure_ascii=False)))


def _insert_planning_receipt(db, actor_id, transaction_id, request_hash, base_revision, result_revision):
    db.execute("INSERT INTO planning_write_receipts VALUES(?,?,?,?,?,?)",
               (actor_id, transaction_id, request_hash, base_revision, result_revision, now_iso()))


def _audited_planning_write(function):
    @wraps(function)
    def write(*args, **kwargs):
        bound = signature(function).bind(*args, **kwargs)
        bound.apply_defaults()
        values = bound.arguments
        audit = {"actorId": values["actor_id"], "actorName": values["actor_name"],
                 "requestId": planning_correlation_id(values["request_id"]) or str(uuid.uuid4()),
                 "sessionId": planning_correlation_id(values["session_id"]),
                 "action": "identity-resolution" if values["identity_resolution"] is not None else "save-planning-delta" if values["delta"] is not None else "save-planning-state",
                 "mode": values["mode"], "force": values["force"],
                 "expectedRevision": values["expected_updated_at"], "currentRevision": None,
                 "resultRevision": None, "outcome": "failed", "changes": {}}
        token = _planning_audit.set(audit)
        try:
            return function(*args, **kwargs)
        except Exception as error:
            audit["outcome"] = "conflict" if isinstance(error, PlanningStateConflict) else "forbidden" if isinstance(error, ProtectedSettingsChange) else "validation-failed" if isinstance(error, ValueError) else "failed"
            audit["resultRevision"] = None
            audit["errorType"] = type(error).__name__
            # The original transaction has rolled back before this independent insert.
            try:
                with connection() as db:
                    _insert_planning_audit(db, audit)
            except Exception:
                logging.getLogger(__name__).warning("Rejected planning write audit could not be persisted", exc_info=False)
            raise
        finally:
            _planning_audit.reset(token)
    return write


def init_database(*, database_path: Path | None = None, upload_dir: Path | None = None) -> None:
    (upload_dir or settings.upload_dir).mkdir(parents=True, exist_ok=True)
    with connection(path_override=database_path) as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS operation_requests (
              actor_id TEXT NOT NULL, kind TEXT NOT NULL, request_id TEXT NOT NULL,
              request_hash TEXT NOT NULL, result_json TEXT NOT NULL,
              PRIMARY KEY(actor_id,kind,request_id)
            );
            CREATE TABLE IF NOT EXISTS type_management_requests (
              id TEXT PRIMARY KEY, actor_id TEXT NOT NULL, actor_name TEXT NOT NULL,
              product TEXT NOT NULL, reason TEXT NOT NULL, status TEXT NOT NULL,
              revision INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL,
              reviewed_at TEXT, reviewer_id TEXT, reviewer_name TEXT,
              decision TEXT, review_note TEXT, result_revision TEXT, review_basis TEXT
            );
            CREATE INDEX IF NOT EXISTS type_requests_actor_idx
              ON type_management_requests(actor_id, created_at DESC);
            CREATE UNIQUE INDEX IF NOT EXISTS type_requests_pending_idx
              ON type_management_requests(actor_id, product) WHERE status='pending';
            CREATE TABLE IF NOT EXISTS planning_write_audit (
              id TEXT PRIMARY KEY, created_at TEXT NOT NULL, metadata_json TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS planning_write_audit_created_idx ON planning_write_audit(created_at);
            CREATE TABLE IF NOT EXISTS planning_write_receipts (
              actor_id TEXT NOT NULL, transaction_id TEXT NOT NULL, request_hash TEXT NOT NULL,
              base_revision TEXT NOT NULL, result_revision TEXT NOT NULL, created_at TEXT NOT NULL,
              PRIMARY KEY(actor_id,transaction_id)
            );
            CREATE TABLE IF NOT EXISTS scenarios (
              id TEXT PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL,
              notes TEXT NOT NULL DEFAULT '', inputs_json TEXT NOT NULL, result_json TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS scenarios_created_at_idx ON scenarios(created_at DESC, id DESC);
            CREATE TABLE IF NOT EXISTS customer_orders (
              order_id TEXT PRIMARY KEY, customer TEXT NOT NULL DEFAULT '', customer_order_no TEXT NOT NULL DEFAULT '',
              due_date TEXT NOT NULL DEFAULT '', priority INTEGER NOT NULL DEFAULT 3,
              order_type TEXT NOT NULL DEFAULT 'Kesin sipariş', allow_partial INTEGER NOT NULL DEFAULT 0,
              partial_delivery_quantity REAL NOT NULL DEFAULT 0, partial_delivery_date TEXT NOT NULL DEFAULT '',
              delivery_milestones_json TEXT NOT NULL DEFAULT '[]',
              updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS order_revisions (
              id TEXT PRIMARY KEY, order_id TEXT NOT NULL, product TEXT NOT NULL, status TEXT NOT NULL,
              created_at TEXT NOT NULL, approved_at TEXT NOT NULL, original_json TEXT NOT NULL,
              request_json TEXT NOT NULL, impact_json TEXT NOT NULL, seed_json TEXT NOT NULL, result_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS planning_state (
              state_key TEXT PRIMARY KEY, seed_json TEXT NOT NULL, updated_at TEXT NOT NULL,
              updated_by_id TEXT NOT NULL DEFAULT '', updated_by_name TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS planning_state_history (
              id TEXT PRIMARY KEY, seed_json TEXT NOT NULL, state_hash TEXT NOT NULL, created_at TEXT NOT NULL,
              created_by_id TEXT NOT NULL DEFAULT '', created_by_name TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS production_sync_baseline (
                state_key TEXT PRIMARY KEY, seed_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS production_sync_backup (
              id TEXT PRIMARY KEY, created_at TEXT NOT NULL, local_updated_at TEXT NOT NULL DEFAULT '',
              source_updated_at TEXT NOT NULL, choices_json TEXT NOT NULL, seed_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS production_sync_state (
              sync_key TEXT PRIMARY KEY, source_updated_at TEXT NOT NULL,
              imported_at TEXT NOT NULL, source_url TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS production_archive_snapshots (
              id TEXT PRIMARY KEY, archive_json TEXT NOT NULL, archive_hash TEXT NOT NULL,
              planning_updated_at TEXT NOT NULL, source TEXT NOT NULL, created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS demand_import_history (
              id TEXT PRIMARY KEY, imported_at TEXT NOT NULL, source_file TEXT NOT NULL,
              snapshot_date TEXT NOT NULL, dataset_json TEXT NOT NULL, summary_json TEXT NOT NULL,
              created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS app_updates (
              id TEXT PRIMARY KEY, title TEXT NOT NULL, bullets_json TEXT NOT NULL,
              created_at TEXT NOT NULL, seen_at TEXT
            );
            CREATE TABLE IF NOT EXISTS app_user_roles (
              email TEXT PRIMARY KEY COLLATE NOCASE,
              role TEXT NOT NULL CHECK(role IN ('admin','operator','viewer','user')),
              updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS app_user_area_roles (
              email TEXT NOT NULL COLLATE NOCASE,
              area TEXT NOT NULL CHECK(area IN ('torna','cubuk-filtre')),
              role TEXT NOT NULL CHECK(role IN ('admin','operator','viewer','readonly')),
              updated_at TEXT NOT NULL,
              PRIMARY KEY (email, area)
            );
            CREATE TABLE IF NOT EXISTS feedbacks (
              id TEXT PRIMARY KEY, author_id TEXT NOT NULL, author_name TEXT NOT NULL,
              page_path TEXT NOT NULL DEFAULT '', body TEXT NOT NULL,
              status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','resolved','canceled')),
              priority INTEGER NOT NULL DEFAULT 2 CHECK(priority IN (1,2,3)),
              production_area TEXT NOT NULL DEFAULT 'torna',
              created_at TEXT NOT NULL, updated_at TEXT NOT NULL, resolved_at TEXT, canceled_at TEXT
            );
            CREATE TABLE IF NOT EXISTS feedback_comments (
              id TEXT PRIMARY KEY, feedback_id TEXT NOT NULL REFERENCES feedbacks(id) ON DELETE CASCADE,
              author_id TEXT NOT NULL, author_name TEXT NOT NULL, body TEXT NOT NULL,
              created_at TEXT NOT NULL, updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS feedback_attachments (
              id TEXT PRIMARY KEY, feedback_id TEXT NOT NULL REFERENCES feedbacks(id) ON DELETE CASCADE,
              author_id TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('image','voice','document')),
              original_name TEXT NOT NULL, content_type TEXT NOT NULL, size INTEGER NOT NULL,
              storage_key TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS feedbacks_updated_idx ON feedbacks(updated_at DESC);
            CREATE INDEX IF NOT EXISTS feedback_comments_feedback_idx ON feedback_comments(feedback_id, created_at);
            CREATE INDEX IF NOT EXISTS feedback_attachments_feedback_idx ON feedback_attachments(feedback_id, created_at);
            CREATE INDEX IF NOT EXISTS demand_import_history_imported_idx ON demand_import_history(imported_at DESC);
            CREATE INDEX IF NOT EXISTS planning_state_history_created_idx ON planning_state_history(created_at DESC);
            CREATE INDEX IF NOT EXISTS production_archive_snapshots_created_idx ON production_archive_snapshots(created_at DESC);
            CREATE INDEX IF NOT EXISTS app_updates_created_idx ON app_updates(created_at DESC);
            """
        )
        request_columns = {row["name"] for row in db.execute("PRAGMA table_info(type_management_requests)").fetchall()}
        if "review_basis" not in request_columns:
            db.execute("ALTER TABLE type_management_requests ADD COLUMN review_basis TEXT")
        roles_schema = db.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='app_user_roles'"
        ).fetchone()
        if roles_schema and "'operator'" not in (roles_schema["sql"] or ""):
            db.executescript(
                """
                CREATE TABLE app_user_roles_migrated (
                  email TEXT PRIMARY KEY COLLATE NOCASE,
                  role TEXT NOT NULL CHECK(role IN ('admin','operator','viewer','user')),
                  updated_at TEXT NOT NULL
                );
                INSERT INTO app_user_roles_migrated(email, role, updated_at)
                SELECT email, role, updated_at FROM app_user_roles;
                DROP TABLE app_user_roles;
                ALTER TABLE app_user_roles_migrated RENAME TO app_user_roles;
                """
            )
        columns = {row["name"] for row in db.execute("PRAGMA table_info(feedbacks)").fetchall()}
        if "priority" not in columns:
            db.execute("ALTER TABLE feedbacks ADD COLUMN priority INTEGER NOT NULL DEFAULT 2")
        if "production_area" not in columns:
            db.execute("ALTER TABLE feedbacks ADD COLUMN production_area TEXT NOT NULL DEFAULT 'torna'")
            _backfill_feedback_production_area(db)
        db.execute("CREATE INDEX IF NOT EXISTS feedbacks_area_updated_idx ON feedbacks(production_area, updated_at DESC)")
        attachment_sql = db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='feedback_attachments'").fetchone()
        if attachment_sql and "'document'" not in (attachment_sql["sql"] or ""):
            db.executescript(
                """
                ALTER TABLE feedback_attachments RENAME TO feedback_attachments_legacy;
                CREATE TABLE feedback_attachments (
                  id TEXT PRIMARY KEY, feedback_id TEXT NOT NULL REFERENCES feedbacks(id) ON DELETE CASCADE,
                  author_id TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('image','voice','document')),
                  original_name TEXT NOT NULL, content_type TEXT NOT NULL, size INTEGER NOT NULL,
                  storage_key TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL
                );
                INSERT INTO feedback_attachments(id,feedback_id,author_id,kind,original_name,content_type,size,storage_key,created_at)
                SELECT id,feedback_id,author_id,kind,original_name,content_type,size,storage_key,created_at
                FROM feedback_attachments_legacy;
                DROP TABLE feedback_attachments_legacy;
                CREATE INDEX IF NOT EXISTS feedback_attachments_feedback_idx ON feedback_attachments(feedback_id, created_at);
                """
            )
        order_columns = {row["name"] for row in db.execute("PRAGMA table_info(customer_orders)").fetchall()}
        if "delivery_milestones_json" not in order_columns:
            db.execute("ALTER TABLE customer_orders ADD COLUMN delivery_milestones_json TEXT NOT NULL DEFAULT '[]'")
        history_columns = {row["name"] for row in db.execute("PRAGMA table_info(planning_state_history)").fetchall()}
        if "state_hash" not in history_columns:
            db.execute("ALTER TABLE planning_state_history ADD COLUMN state_hash TEXT NOT NULL DEFAULT ''")
        history_without_hash = db.execute(
            "SELECT id, seed_json FROM planning_state_history WHERE state_hash=''"
        ).fetchall()
        if history_without_hash:
            db.executemany(
                "UPDATE planning_state_history SET state_hash=? WHERE id=?",
                [
                    (hashlib.sha256(row["seed_json"].encode("utf-8")).hexdigest(), row["id"])
                    for row in history_without_hash
                ],
            )
        if "created_by_id" not in history_columns:
            db.execute("ALTER TABLE planning_state_history ADD COLUMN created_by_id TEXT NOT NULL DEFAULT ''")
        if "created_by_name" not in history_columns:
            db.execute("ALTER TABLE planning_state_history ADD COLUMN created_by_name TEXT NOT NULL DEFAULT ''")
        state_columns = {row["name"] for row in db.execute("PRAGMA table_info(planning_state)").fetchall()}
        if "updated_by_id" not in state_columns:
            db.execute("ALTER TABLE planning_state ADD COLUMN updated_by_id TEXT NOT NULL DEFAULT ''")
        if "updated_by_name" not in state_columns:
            db.execute("ALTER TABLE planning_state ADD COLUMN updated_by_name TEXT NOT NULL DEFAULT ''")
        current_state = db.execute(
            "SELECT seed_json, updated_at FROM planning_state WHERE state_key='default'"
        ).fetchone()
        handover_table = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='production_handover'").fetchone()
        imported_opening = bool(handover_table and db.execute("SELECT 1 FROM production_handover WHERE id='default'").fetchone())
        if current_state is not None:
            initial_seed = _loads(current_state["seed_json"])
            if "rawMaterialSettings" not in initial_seed and not imported_opening:
                initial_seed["rawMaterialSettings"] = initial_raw_material_settings()
                db.execute("UPDATE planning_state SET seed_json=?, updated_at=? WHERE state_key='default'",
                           (json.dumps(initial_seed, ensure_ascii=False), now_iso()))
            if "productWeights" not in initial_seed and not imported_opening:
                initial_seed["productWeights"] = initial_product_weights()
                db.execute("UPDATE planning_state SET seed_json=?, updated_at=? WHERE state_key='default'",
                           (json.dumps(initial_seed, ensure_ascii=False), now_iso()))
            _insert_production_archive_snapshot(
                db,
                _loads(current_state["seed_json"]),
                current_state["updated_at"],
                "database-init",
            )


    from .collaboration import init_collaboration
    with connection(path_override=database_path) as db:
        if database_path is not None or production_area.get() == "torna":
            db.execute("""CREATE TABLE IF NOT EXISTS shared_holidays (
                id TEXT PRIMARY KEY CHECK(id='default'), holidays_json TEXT NOT NULL, updated_at TEXT NOT NULL,
                updated_by_id TEXT NOT NULL DEFAULT '', updated_by_name TEXT NOT NULL DEFAULT '')""")
        init_collaboration(db)
        from .handover import init_handover
        init_handover(db)


def _loads(value: str) -> Any:
    return json.loads(value)


def migrate_saved_direct_gkm_route() -> None:
    """Upgrade the live catalog atomically during application startup."""
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT seed_json FROM planning_state WHERE state_key='default'").fetchone()
        if row is None:
            return
        seed = _loads(row["seed_json"])
        if not _migrate_saved_direct_gkm_route(seed):
            return
        timestamp = now_iso()
        serialized = json.dumps(seed, ensure_ascii=False)
        db.execute("UPDATE planning_state SET seed_json=?, updated_at=? WHERE state_key='default'",
                   (serialized, timestamp))
        _insert_planning_history(db, seed, serialized, timestamp, prefix="route-migration")


def _migrate_saved_direct_gkm_route(seed: dict[str, Any]) -> bool:
    if production_area.get() == "cubuk-filtre" or seed.get("productionArea") == "cubuk-filtre":
        return False
    master = seed.get("processMasterData")
    if not isinstance(master, dict) or not isinstance(master.get("products"), list):
        return False

    def matches(row):
        return isinstance(row, dict) and str(row.get("product", "")).strip().upper() == "R902719812"

    product = next((row for row in master["products"] if matches(row)), None)
    if not product or product.get("route"):
        return False
    from .collaboration import run_domain
    # The browser and startup use the same decision. Historic facts stay in
    # SQLite, so only the affected product and its open records cross the runtime.
    relevant = {
        "processMasterData": {"products": [product]},
        "orders": [row for row in seed.get("orders") or [] if matches(row)],
        "manualBatches": [row for row in seed.get("manualBatches") or [] if matches(row)],
        "savedBatches": [row for row in seed.get("savedBatches") or [] if matches(row)],
        "machines": [row for row in seed.get("machines") or [] if matches(row.get("currentJob"))],
        "wipLots": [row for row in seed.get("wipLots") or [] if matches(row)],
        "processCurrentJobs": [row for row in seed.get("processCurrentJobs") or [] if matches(row)],
    }
    result = run_domain({"action": "migrateSavedDirectGkmRoute", "seed": relevant})
    if not result["result"]["changed"]:
        return False
    updated = result["seed"]["processMasterData"]["products"][0]
    product.update(updated)
    if result["seed"].get("planNeedsRecalculation"):
        seed["planNeedsRecalculation"] = True
    return True


def order_details() -> list[dict[str, Any]]:
    with connection() as db:
        rows = db.execute("SELECT * FROM customer_orders").fetchall()
    details = []
    for row in rows:
        milestones = _loads(row["delivery_milestones_json"] or "[]")
        if not milestones and row["allow_partial"] and row["partial_delivery_quantity"] and row["partial_delivery_date"]:
            milestones = [{"id": "legacy-partial", "quantity": row["partial_delivery_quantity"], "date": row["partial_delivery_date"]}]
        details.append({
            "id": row["order_id"], "dueDate": row["due_date"], "allowPartial": bool(milestones),
            "partialDeliveryQuantity": milestones[0]["quantity"] if milestones else 0,
            "partialDeliveryDate": milestones[0]["date"] if milestones else "",
            "deliveryMilestones": milestones,
        })
    return details


def _save_orders(db: sqlite3.Connection, orders: list[dict[str, Any]], timestamp: str, replace: bool = False) -> None:
    if replace:
        db.execute("DELETE FROM customer_orders")
    db.executemany(
        """INSERT INTO customer_orders (order_id,due_date,allow_partial,partial_delivery_quantity,partial_delivery_date,delivery_milestones_json,updated_at)
        VALUES (?,?,?,?,?,?,?) ON CONFLICT(order_id) DO UPDATE SET due_date=excluded.due_date,
        allow_partial=excluded.allow_partial,partial_delivery_quantity=excluded.partial_delivery_quantity,
        partial_delivery_date=excluded.partial_delivery_date,delivery_milestones_json=excluded.delivery_milestones_json,
        updated_at=excluded.updated_at""",
        [(
            order["id"], order.get("dueDate", ""), int(bool(order.get("deliveryMilestones")) or order.get("allowPartial", False)),
            (order.get("deliveryMilestones") or [{}])[0].get("quantity", order.get("partialDeliveryQuantity", 0)),
            (order.get("deliveryMilestones") or [{}])[0].get("date", order.get("partialDeliveryDate", "")),
            json.dumps(order.get("deliveryMilestones") or [], ensure_ascii=False), timestamp,
        ) for order in orders],
    )


def planning_state() -> dict[str, Any] | None:
    with connection() as db:
        row = db.execute("SELECT seed_json, updated_at, updated_by_id, updated_by_name FROM planning_state WHERE state_key='default'").fetchone()
    if row is None:
        return None
    from .handover import generation
    seed = _loads(row["seed_json"])
    return {
        "generation": generation(),
        "seed": seed,
        "updatedAt": row["updated_at"],
        "updatedBy": {"id": row["updated_by_id"], "name": row["updated_by_name"]},
        "stateHash": state_hash(seed),
        "patchVersion": 1,
    }


def planning_transaction_status(actor_id: str, transaction_id: str) -> dict[str, Any]:
    """Read this actor's receipt and current state from one database snapshot."""
    if not planning_correlation_id(transaction_id):
        raise ValueError("Kayıt isteği kimliği geçersiz.")
    with connection() as db:
        db.execute("BEGIN")
        receipt = db.execute("SELECT result_revision FROM planning_write_receipts WHERE actor_id=? AND transaction_id=?",
                             (actor_id, transaction_id)).fetchone()
        row = db.execute("SELECT seed_json,updated_at,updated_by_id,updated_by_name FROM planning_state WHERE state_key='default'").fetchone()
        seed = _loads(row["seed_json"]) if row else None
        current = {"seed": seed, "updatedAt": row["updated_at"],
                   "updatedBy": {"id": row["updated_by_id"], "name": row["updated_by_name"]},
                   "stateHash": state_hash(seed), "patchVersion": 1} if row else None
        return {"committed": receipt is not None, "appliedRevision": receipt["result_revision"] if receipt else "", "current": current}


def planning_state_history() -> list[dict[str, Any]]:
    with connection() as db:
        rows = db.execute(
            "SELECT id, seed_json, created_at, created_by_id, created_by_name FROM planning_state_history ORDER BY created_at DESC LIMIT 20"
        ).fetchall()
    return [{
        "id": row["id"],
        "seed": _loads(row["seed_json"]),
        "createdAt": row["created_at"],
        "createdBy": {"id": row["created_by_id"], "name": row["created_by_name"]},
    } for row in rows]



def planning_history_summaries() -> list[dict[str, Any]]:
    with connection() as db:
        rows = db.execute("""SELECT h.id,h.created_at,h.created_by_id,h.created_by_name,
            (SELECT COUNT(*) FROM json_each(h.seed_json,'$.wipLots') lot
             WHERE json_extract(lot.value,'$.availableQuantity') > 0
             AND COALESCE(json_extract(lot.value,'$.stage'),'') NOT IN ('delivered','scrapped')) AS open_wip_count
            FROM planning_state_history h ORDER BY created_at DESC LIMIT 20""").fetchall()
    return [{"id": r["id"], "createdAt": r["created_at"],
             "createdBy": {"id": r["created_by_id"], "name": r["created_by_name"]},
             "openWipCount": r["open_wip_count"]} for r in rows]


def planning_history_detail(record_id: str) -> dict[str, Any] | None:
    with connection() as db:
        row = db.execute("SELECT * FROM planning_state_history WHERE id=?", (record_id,)).fetchone()
    return None if row is None else {"id": row["id"], "seed": _loads(row["seed_json"]),
        "createdAt": row["created_at"], "createdBy": {"id": row["created_by_id"], "name": row["created_by_name"]}}


def revision_summaries() -> list[dict[str, Any]]:
    with connection() as db:
        rows = db.execute("""SELECT id,order_id,product,status,created_at,approved_at,
            original_json,request_json,impact_json FROM order_revisions ORDER BY approved_at DESC""").fetchall()
    return [{"id": r["id"], "orderId": r["order_id"], "product": r["product"], "status": r["status"],
        "createdAt": r["created_at"], "approvedAt": r["approved_at"], "original": _loads(r["original_json"]),
        "requested": _loads(r["request_json"]), "impact": _loads(r["impact_json"])} for r in rows]


def revision_detail(record_id: str) -> dict[str, Any] | None:
    with connection() as db:
        r = db.execute("SELECT * FROM order_revisions WHERE id=?", (record_id,)).fetchone()
    return None if r is None else {"id": r["id"], "orderId": r["order_id"], "product": r["product"], "status": r["status"],
        "createdAt": r["created_at"], "approvedAt": r["approved_at"], "original": _loads(r["original_json"]),
        "requested": _loads(r["request_json"]), "impact": _loads(r["impact_json"]),
        "seed": _loads(r["seed_json"]), "result": _loads(r["result_json"])}

def production_archive_history() -> list[dict[str, Any]]:
    """Return the durable, unpruned archive snapshots used for recovery."""
    with connection() as db:
        rows = db.execute(
            """SELECT id, archive_json, archive_hash, planning_updated_at, source, created_at
            FROM production_archive_snapshots ORDER BY created_at DESC"""
        ).fetchall()
    return [{
        "id": row["id"],
        "productionHistory": _loads(row["archive_json"]),
        "archiveHash": row["archive_hash"],
        "planningUpdatedAt": row["planning_updated_at"],
        "source": row["source"],
        "createdAt": row["created_at"],
    } for row in rows]


def production_sync_status() -> dict[str, Any] | None:
    with connection() as db:
        row = db.execute(
            "SELECT source_updated_at, imported_at, source_url FROM production_sync_state WHERE sync_key='production'"
        ).fetchone()
    if row is None:
        return None
    return {
        "sourceUpdatedAt": row["source_updated_at"],
        "importedAt": row["imported_at"],
        "sourceUrl": row["source_url"],
    }


class PlanningStateConflict(RuntimeError):
    def __init__(self, current: dict[str, Any]):
        super().__init__("Planning state was updated by another session.")
        self.current = current


class ProtectedSettingsChange(RuntimeError):
    pass


PROTECTED_SETTINGS_FIELDS = ("processWaitSettings", "holidays", "calendarEvents", "setupSettings", "productWeights", "rawMaterialSettings", "flowSettings", "filterWaitShifts", "filterQualityShifts", "filterSingleMachineThreshold")


def protected_settings_changed(incoming: dict[str, Any], current: dict[str, Any] | None) -> bool:
    if current is None:
        return any(incoming.get(field) not in (None, [], {}) for field in PROTECTED_SETTINGS_FIELDS)
    return any(incoming.get(field) != current.get(field) for field in PROTECTED_SETTINGS_FIELDS)


def _insert_planning_history(
    db: sqlite3.Connection,
    seed: dict[str, Any],
    serialized_seed: str,
    timestamp: str,
    prefix: str = "planning",
    actor_id: str = "",
    actor_name: str = "",
    schema: str = "main",
) -> dict[str, Any]:
    history_id = f"{prefix}-{uuid.uuid4()}"
    state_hash = hashlib.sha256(serialized_seed.encode("utf-8")).hexdigest()
    db.execute(
        f"INSERT INTO {schema}.planning_state_history(id,seed_json,state_hash,created_at,created_by_id,created_by_name) VALUES(?,?,?,?,?,?)",
        (history_id, serialized_seed, state_hash, timestamp, actor_id, actor_name),
    )
    stale = db.execute(
        f"SELECT id FROM {schema}.planning_state_history ORDER BY created_at DESC LIMIT -1 OFFSET 20"
    ).fetchall()
    if stale:
        db.executemany(f"DELETE FROM {schema}.planning_state_history WHERE id=?", [(row["id"],) for row in stale])
    return {"id": history_id, "seed": seed, "createdAt": timestamp, "createdBy": {"id": actor_id, "name": actor_name}}


OPERATIONAL_ROOT_FIELDS = (
    "productionInterruptions",
    "productionCancellations",
    "shipmentEvidence",
    "productionHistory",
    "wipLots",
    "wipMovements",
    "planningEvents",
    "processCurrentJobs",
)


def preserve_live_operations(incoming: dict[str, Any], current: dict[str, Any] | None, *, reconcile: bool = True) -> dict[str, Any]:
    """Apply planning inputs without allowing a stale snapshot to replace factory truth."""
    if current is None:
        return reconcile_turning_seed(incoming)
    merged = json.loads(json.dumps(incoming, ensure_ascii=False))
    changed_inputs = False
    if "shipmentEvidence" not in current:
        merged.pop("shipmentEvidence", None)
    for field in OPERATIONAL_ROOT_FIELDS:
        if field in current:
            if field != "planningEvents" and merged.get(field) != current[field]:
                changed_inputs = True
            merged[field] = current[field]

    current_machines = {
        machine.get("id"): machine
        for machine in current.get("machines", [])
        if isinstance(machine, dict) and isinstance(machine.get("id"), str)
    }
    for machine in merged.get("machines", []):
        if not isinstance(machine, dict):
            continue
        live_machine = current_machines.get(machine.get("id"))
        if live_machine is None:
            continue
        if "currentJob" in live_machine:
            changed_inputs |= machine.get("currentJob") != live_machine["currentJob"]
            machine["currentJob"] = live_machine["currentJob"]
        if "operationalAvailableStart" in live_machine:
            changed_inputs |= machine.get("operationalAvailableStart") != live_machine["operationalAvailableStart"]
            machine["operationalAvailableStart"] = live_machine["operationalAvailableStart"]
    incoming_ids = {machine.get("id") for machine in merged.get("machines", []) if isinstance(machine, dict)}
    missing_live = [machine for identity, machine in current_machines.items() if identity not in incoming_ids and machine.get("currentJob", {}).get("quantity", 0) > 0]
    if missing_live:
        merged["machines"] = merged.get("machines", []) + json.loads(json.dumps(missing_live))
        changed_inputs = True
    if changed_inputs or ("planNeedsRecalculation" not in incoming and current.get("planNeedsRecalculation")):
        merged["planNeedsRecalculation"] = True
    return reconcile_turning_seed(merged) if reconcile else merged


def _insert_production_archive_snapshot(
    db: sqlite3.Connection,
    seed: dict[str, Any],
    planning_updated_at: str,
    source: str,
) -> dict[str, Any] | None:
    archive = seed.get("productionHistory")
    if not isinstance(archive, list):
        archive = []
    serialized = json.dumps(archive, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    archive_hash = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    latest = db.execute(
        "SELECT archive_hash FROM production_archive_snapshots ORDER BY created_at DESC LIMIT 1"
    ).fetchone()
    if latest is not None and latest["archive_hash"] == archive_hash:
        return None
    snapshot_id = f"archive-{uuid.uuid4()}"
    created_at = now_iso()
    db.execute(
        """INSERT INTO production_archive_snapshots
        (id,archive_json,archive_hash,planning_updated_at,source,created_at)
        VALUES(?,?,?,?,?,?)""",
        (snapshot_id, serialized, archive_hash, planning_updated_at, source, created_at),
    )
    return {
        "id": snapshot_id,
        "productionHistory": archive,
        "archiveHash": archive_hash,
        "planningUpdatedAt": planning_updated_at,
        "source": source,
        "createdAt": created_at,
    }


def has_route_commitments(seed: dict[str, Any]) -> bool:
    return any(isinstance(batch, dict) and batch.get("routeCommitted") for batch in seed.get("manualBatches", [])) or any(
        isinstance(item, dict) and (item.get("routeMode") or item.get("queueOrder") is not None)
        for item in seed.get("processOperationOverrides", [])
    )


@_audited_planning_write
def save_planning_state(
    seed: dict[str, Any],
    expected_updated_at: str | None = None,
    force: bool = False,
    mode: str = "planning",
    actor_id: str = "",
    actor_name: str = "",
    can_manage_settings: bool = False,
    flow_settings_version: int = 0,
    route_placement_version: int = 0,
    production_split_version: int = 0,
    process_wait_settings_version: int = 0,
    stock_planning_version: int = 0,
    monthly_planning_version: int = 0,
    identity_resolution: dict[str, Any] | None = None,
    request_id: str = "",
    session_id: str = "",
    delta: dict[str, Any] | None = None,
    base_hash: str = "",
    transaction_id: str = "",
    internal_connection: sqlite3.Connection | None = None,
    shared_inputs_only: bool = False,
) -> dict[str, Any]:
    with (nullcontext(internal_connection) if internal_connection is not None else connection()) as db:
        holiday_link: HolidayLink | None = None
        if not db.in_transaction:
            if identity_resolution is None and changes_holidays(db, seed, delta):
                holiday_link = link_areas(db)
                begin_linked(db, holiday_link)
            else:
                db.execute("BEGIN IMMEDIATE")
        timestamp = now_iso()
        row = db.execute("SELECT seed_json, updated_at, updated_by_id, updated_by_name FROM planning_state WHERE state_key='default'").fetchone()
        current_seed = _loads(row["seed_json"]) if row else None
        current = None if row is None else {"seed": current_seed, "updatedAt": row["updated_at"],
            "updatedBy": {"id": row["updated_by_id"], "name": row["updated_by_name"]},
            "stateHash": state_hash(current_seed), "patchVersion": 1}
        audit = _planning_audit.get()
        audit["currentRevision"] = current["updatedAt"] if current else ""
        audit["changes"] = _audit_changes(current["seed"] if current else None, seed)
        request_hash = ""
        if delta is not None:
            if (identity_resolution is not None or not planning_correlation_id(transaction_id)
                    or expected_updated_at is None):
                raise ValueError("Kayıt farkı için istek kimliği ve ortak sürüm gereklidir.")
            identity = {"delta": delta, "baseHash": base_hash,
                "expectedUpdatedAt": expected_updated_at, "mode": mode, "force": force,
                "flowSettingsVersion": flow_settings_version, "routePlacementVersion": route_placement_version,
                "productionSplitVersion": production_split_version, "processWaitSettingsVersion": process_wait_settings_version}
            full_identity = {**identity, "stockPlanningVersion": stock_planning_version, "monthlyPlanningVersion": monthly_planning_version}
            request_hash = "v2:" + state_hash(full_identity)
            receipt = db.execute("SELECT * FROM planning_write_receipts WHERE actor_id=? AND transaction_id=?",
                                 (actor_id, transaction_id)).fetchone()
            if receipt:
                if receipt["request_hash"] not in (request_hash, state_hash(identity), state_hash(full_identity)):
                    raise ValueError("Aynı istek kimliği farklı bir değişiklik için kullanılamaz. Yerel kopyayı koruyun.")
                if current is None:
                    raise ValueError("Onaylı kaydın güncel ortak sürümü bulunamadı. Sistem yöneticisine bildirin.")
                audit.update(outcome="replayed", resultRevision=current["updatedAt"], changes={},
                             appliedRevision=receipt["result_revision"])
                _insert_planning_audit(db, audit)
                return {**current, "transactionId": transaction_id, "appliedRevision": receipt["result_revision"],
                        "replayed": True, "historyEntry": None, "archiveSnapshot": None}
            if (expected_updated_at != (current["updatedAt"] if current else "")
                    or base_hash != (current["stateHash"] if current else "")):
                raise PlanningStateConflict(current or {"seed": None, "updatedAt": "", "stateHash": "", "patchVersion": 1})
            seed = apply_delta(current["seed"] if current else {}, delta)
            audit["changes"] = _audit_changes(current["seed"] if current else None, seed)
        if identity_resolution is None:
            validate_seed_area(seed)
        if shared_inputs_only:
            if current and expected_updated_at != current["updatedAt"]:
                raise PlanningStateConflict(current)
            from .collaboration import assert_shared_inputs_only
            assert_shared_inputs_only(current["seed"] if current else None, seed, can_manage_settings)
        submitted_seed = json.loads(json.dumps(seed)) if delta is not None else None
        unresolved = bool(current and inspect_turning_queue(current["seed"])["conflicts"])
        if (unresolved or identity_resolution is not None) and (expected_updated_at is None or expected_updated_at != (current["updatedAt"] if current else "")):
            raise PlanningStateConflict(current or {"seed": None, "updatedAt": ""})
        if identity_resolution is not None:
            if current is None:
                raise ValueError("Düzeltilecek ortak plan bulunamadı.")
            seed = repair_turning_identity(current["seed"], identity_resolution)
            target = next(b for b in current["seed"].get("manualBatches", []) if b.get("id") == identity_resolution["batchId"])
            detail = f'İş emri {target.get("workOrder", "")} → {identity_resolution.get("workOrder", "")}' if identity_resolution["action"] == "work-order" else "Doğrulanmış mükerrer kuyruk kaydı kaldırıldı; üretim kayıtları korundu"
            seed["planningEvents"] = [{"id": f"identity-review-{uuid.uuid4()}", "createdAt": timestamp,
                "type": "work-order" if identity_resolution["action"] == "work-order" else "remove",
                "machineId": target.get("machineId", ""), "batchId": target["id"],
                "message": f'{target.get("product", "")} · {detail}. Neden: {identity_resolution["reason"].strip()} · {actor_name}',
            }, *seed.get("planningEvents", [])][:200]
            seed["planNeedsRecalculation"] = True
            seed.pop("lastAutomaticPlan", None)
            seed.pop("planRunSequence", None)
        if "processWaitSettings" in seed:
            from .process_waits import validate_process_wait_settings
            validate_process_wait_settings(seed["processWaitSettings"])
        if process_wait_settings_version < 1 and ("processWaitSettings" in seed or current and "processWaitSettings" in current["seed"]):
            raise ValueError("Proses bekleme ayarlarını korumak için uygulamayı yenileyin.")
        if current and "processWaitSettings" in current["seed"] and "processWaitSettings" not in seed:
            seed = {**seed, "processWaitSettings": current["seed"]["processWaitSettings"]}
        if current and "flowSettings" in current["seed"] and "flowSettings" not in seed:
            seed = {**seed, "flowSettings": current["seed"]["flowSettings"]}
        seed = preserve_missing_weights(seed, current["seed"] if current else None)
        from .product_type_deletion import preserve_type_retirement
        seed = preserve_type_retirement(seed, current["seed"] if current else None)

        current_updated_at = current["updatedAt"] if current else ""
        if mode != "planning" and current and expected_updated_at is None:
            raise ValueError("Operasyon kaydı için güncel ortak sürüm gereklidir. Ortak veriyi yükleyin.")
        if (not force or mode != "planning") and expected_updated_at is not None and current_updated_at != expected_updated_at:
            raise PlanningStateConflict(current or {"seed": None, "updatedAt": ""})
        if stock_planning_version < 1 and any(uses_stock_planning(state) for state in [seed, current["seed"] if current else {}]):
            raise ValueError("Günlük sipariş, stok ve bekleme takvimini korumak için uygulamayı yenileyin.")
        if monthly_planning_version < 1 and any((state.get("monthlyCustomerDemand") is not None or "filterQualityShifts" in state or "filterInitialStockSetup" in state or "filterMonthlyDeliveryBaselines" in state) for state in [seed, current["seed"] if current else {}]):
            raise ValueError("Aylık müşteri planını korumak için uygulamayı yenileyin.")
        # Initial count is a one-time physical baseline. Order/scenario saves cannot erase or replace it.
        previous_setup = (current['seed'].get('filterInitialStockSetup') or (current['seed'].get('monthlyCustomerDemand') or {}).get('stockReconciliation')) if current else None
        if previous_setup:
            if 'sourceRows' not in previous_setup:
                previous_setup = {**previous_setup, 'sourceRows': (current['seed'].get('monthlyCustomerDemand') or {}).get('openingStock',{}).get('rows',[])}
            incoming_setup = seed.get('filterInitialStockSetup')
            if incoming_setup is not None and incoming_setup != previous_setup:
                raise ValueError('Başlangıç sayımı bir kez uygulanır. Normal stok işlemlerini kullanın.')
            seed = {**seed, 'filterInitialStockSetup': previous_setup}
        previous_monthly=(current['seed'].get('monthlyCustomerDemand') or {}) if current else {}
        next_monthly=seed.get('monthlyCustomerDemand') or {}
        manual_delivery_mode = bool(next_monthly.get('manualDeliveryMode'))
        excluded_baseline_keys = {'handovers', 'snapshotDate', 'shipmentsThrough', 'importedAt'} if manual_delivery_mode else {'handovers'}
        if current and current['seed'].get('filterMonthlyDeliveryBaselines'):
            prior_baselines=current['seed']['filterMonthlyDeliveryBaselines']
            incoming_baselines=seed.get('filterMonthlyDeliveryBaselines',prior_baselines)
            seed={**seed,'filterMonthlyDeliveryBaselines':incoming_baselines}
            for prior in prior_baselines:
                incoming=next((item for item in incoming_baselines if item.get('year')==prior['year']),None) if isinstance(incoming_baselines,list) else None
                if incoming is None or {k:v for k,v in incoming.items() if k not in excluded_baseline_keys}!={k:v for k,v in prior.items() if k not in excluded_baseline_keys}:
                    raise ValueError('Kayıtlı teslimat kesimi korunmalıdır.')
        if previous_monthly.get('year')==next_monthly.get('year') and previous_monthly.get('deliveryBaseline'):
            if {k:v for k,v in (next_monthly.get('deliveryBaseline') or {}).items() if k not in excluded_baseline_keys}!={k:v for k,v in previous_monthly['deliveryBaseline'].items() if k not in excluded_baseline_keys}:
                raise ValueError('Kayıtlı teslimat kesimi korunmalıdır. Aylık ihtiyacı güncel kayıttan düzenleyin.')
        validate_stock_planning(seed)
        if "flowSettings" in seed:
            validate_flow_settings(seed["flowSettings"])
            if production_area.get() == "cubuk-filtre" and seed["flowSettings"]["enabled"]:
                raise ValueError("Saat bazlı akış ayarları yalnız Piston / Center Pin alanında kullanılabilir.")
        if flow_settings_version < 1 and any((state.get("flowSettings") or {}).get("enabled") for state in [seed, current["seed"] if current else {}]):
            raise ValueError("Saat bazlı akış ayarlarını korumak için uygulamayı yenileyip ortak veriyi tekrar yükleyin.")
        if production_split_version < 1 and any(
            item.get("kind") == "partial-completion"
            for state in [seed, current["seed"] if current else {}]
            for item in state.get("productionInterruptions", [])
        ):
            raise ValueError("Kısmi üretim aktarımını korumak için uygulamayı yenileyip ortak veriyi tekrar yükleyin.")
        if route_placement_version < 1 and (has_route_commitments(seed) or current and has_route_commitments(current["seed"])):
            raise ValueError("Kaydedilmiş üretim akışı tercihlerini korumak için uygulamayı yenileyin. Eski sürümden kayıt yapılamaz.")
        if not can_manage_settings and shared_inputs_only:
            from .input_permissions import assert_user_configuration, InputPermissionError
            try:
                assert_user_configuration(current["seed"] if current else None, seed, operational=not shared_inputs_only)
            except InputPermissionError as error:
                raise ProtectedSettingsChange(str(error)) from error
        elif not can_manage_settings and protected_settings_changed(seed, current["seed"] if current else None):
            raise ProtectedSettingsChange("Ayarlar yalnızca yöneticiler tarafından değiştirilebilir")
        if "adviceSettings" in seed:
            advice = seed["adviceSettings"]
            days = advice.get("staleChargeDays") if isinstance(advice, dict) else None
            if not isinstance(advice, dict) or advice.get("version") != 1 or not isinstance(days, int) or isinstance(days, bool) or not 1 <= days <= 365:
                raise ValueError("Hareketsiz şarj eşiği 1–365 tam gün olmalıdır.")
        if "productWeights" in seed:
            validate_product_weights(seed["productWeights"])
        if "rawMaterialSettings" in seed:
            validate_raw_material_settings(seed["rawMaterialSettings"])
        if mode != "planning" and current and current["seed"].get("productionInterruptions") and "productionInterruptions" not in seed:
            raise ValueError("Yarım üretim kayıtlarını korumak için uygulamayı yenileyip ortak veriyi tekrar yükleyin.")
        saved_seed = preserve_live_operations(seed, current["seed"] if current else None, reconcile=not unresolved) if mode == "planning" else seed
        if (saved_seed.get("productionArea") or production_area.get()) == "cubuk-filtre" and current and isinstance(current.get("seed"), dict):
            prev_seed = current["seed"]
            prev_products = {row.get("product"): row for row in prev_seed.get("products", []) if isinstance(row, dict)}
            for row in saved_seed.get("products", []):
                if not isinstance(row, dict) or row.get("retired"):
                    continue
                code = row.get("product")
                prev_row = prev_products.get(code)
                if not prev_row:
                    continue
                old_eligible = prev_row.get("eligibleMachines") if isinstance(prev_row.get("eligibleMachines"), list) else []
                old_inactive = set(prev_row.get("inactiveMachineIds") or [])
                old_active_count = sum(1 for mid in old_eligible if mid not in old_inactive)
                new_eligible = row.get("eligibleMachines") if isinstance(row.get("eligibleMachines"), list) else []
                new_inactive = set(row.get("inactiveMachineIds") or [])
                new_active_count = sum(1 for mid in new_eligible if mid not in new_inactive)
                if old_active_count >= 1 and new_active_count == 0:
                    raise ValueError(f"{code} · Torna için en az bir aktif kaynak kalmalıdır.")
            prev_master_products = {
                row.get("product"): row
                for row in ((prev_seed.get("processMasterData") or {}).get("products") or [])
                if isinstance(row, dict)
            }
            for row in ((saved_seed.get("processMasterData") or {}).get("products") or []):
                if not isinstance(row, dict):
                    continue
                code = row.get("product")
                prev_row = prev_master_products.get(code)
                if not prev_row:
                    continue
                prev_procs = {p.get("process"): p for p in (prev_row.get("processes") or []) if isinstance(p, dict)}
                for proc in (row.get("processes") or []):
                    if not isinstance(proc, dict):
                        continue
                    pname = proc.get("process")
                    prev_proc = prev_procs.get(pname)
                    if not prev_proc:
                        continue
                    old_prio = prev_proc.get("resourcePriority") if isinstance(prev_proc.get("resourcePriority"), list) else []
                    old_inact = set(prev_proc.get("inactiveResourceIds") or [])
                    old_active_count = sum(1 for rid in old_prio if rid not in old_inact)
                    new_prio = proc.get("resourcePriority") if isinstance(proc.get("resourcePriority"), list) else []
                    new_inact = set(proc.get("inactiveResourceIds") or [])
                    new_active_count = sum(1 for rid in new_prio if rid not in new_inact)
                    if old_active_count >= 1 and new_active_count == 0:
                        raise ValueError(f"{code} · {pname} için en az bir aktif kaynak kalmalıdır.")
        from .product_type_deletion import assert_product_type_deletion_safe
        assert_product_type_deletion_safe(current["seed"] if current else None, saved_seed)
        from .piston_controls import assert_pasif_transition, validate_production_cancellations
        if identity_resolution is None:
            assert_pasif_transition(current["seed"] if current else None, saved_seed)
        saved_seed = validate_production_cancellations(current["seed"] if current else None, saved_seed, actor_id, actor_name, timestamp)
        if identity_resolution is not None:
            # The server built and validated the complete repair from its own revision.
            pass
        elif unresolved:
            assert_turning_identity_transition(current["seed"], saved_seed)
            saved_seed = {**saved_seed, "planNeedsRecalculation": True}
        else:
            checked_seed = reconcile_turning_seed(saved_seed)
            if mode != "planning" and checked_seed != saved_seed:
                raise ValueError("Mevcut üretim veya tamamlanmış şarj kuyrukta tekrar bulunuyor. Ortak veriyi yükleyip işlemi yeniden deneyin.")
            saved_seed = checked_seed
        if current is None and holiday_link:
            # A new workspace starts with the list that both areas already use.
            common = stored_holidays(db, holiday_link)
            if common:
                saved_seed = {**saved_seed, "holidays": common}
        if not same_holidays(saved_seed.get("holidays"), (current["seed"] if current else {}).get("holidays")):
            if holiday_link is None:
                if internal_connection is None:
                    # The plan changed between the first read and the lock.
                    raise PlanningStateConflict(current or {"seed": None, "updatedAt": ""})
                raise ValueError("Resmi tatiller iki üretim alanında ortaktır. Yalnız Ayarlar → Resmi tatiller bölümünden değiştirin.")
            publish_holidays(db, holiday_link, saved_seed.get("holidays") or [], timestamp, actor_id, actor_name)
        saved_hash = state_hash(saved_seed)
        correction = build_delta(submitted_seed, saved_seed) if delta is not None else None
        serialized_seed = json.dumps(saved_seed, ensure_ascii=False)
        db.execute(
            """INSERT INTO planning_state(state_key,seed_json,updated_at,updated_by_id,updated_by_name) VALUES('default',?,?,?,?)
            ON CONFLICT(state_key) DO UPDATE SET seed_json=excluded.seed_json,updated_at=excluded.updated_at,
            updated_by_id=excluded.updated_by_id,updated_by_name=excluded.updated_by_name""",
            (serialized_seed, timestamp, actor_id, actor_name),
        )
        # Order dates/milestones must commit with the seed and its version.
        # A separate browser PUT /orders can otherwise outlive a 409 conflict.
        if "orders" in saved_seed:
            orders = saved_seed["orders"]
            if not isinstance(orders, list) or any(not isinstance(order, dict) or not isinstance(order.get("id"), str) or not order["id"] for order in orders):
                raise ValueError("Sipariş kayıtları ve kimlikleri geçerli olmalıdır")
            _save_orders(db, orders, timestamp)
        previous_demand = current["seed"].get("customerDemand") if current else None
        accepted_demand = saved_seed.get("customerDemand")
        if accepted_demand != previous_demand:
            if previous_demand:
                _insert_demand_import_history(db, previous_demand)
            if accepted_demand:
                _insert_demand_import_history(db, accepted_demand)
        history_entry = _insert_planning_history(db, saved_seed, serialized_seed, timestamp, actor_id=actor_id, actor_name=actor_name)
        archive_snapshot = _insert_production_archive_snapshot(db, saved_seed, timestamp, mode)
        audit.update(outcome="saved", resultRevision=timestamp, changes=_audit_changes(current["seed"] if current else None, saved_seed))
        _insert_planning_audit(db, audit)
        if delta is not None:
            _insert_planning_receipt(db, actor_id, transaction_id, request_hash, expected_updated_at, timestamp)
    return {"seed": saved_seed, "updatedAt": timestamp, "updatedBy": {"id": actor_id, "name": actor_name},
            "stateHash": saved_hash, "patchVersion": 1,
            "transactionId": transaction_id or None, "appliedRevision": timestamp, "replayed": False,
            "correction": correction,
            "historyEntry": history_entry, "archiveSnapshot": archive_snapshot}


class RefreshPreviewStale(Exception):
    """The reviewed preview no longer matches the stored or source state."""


PRODUCTION_SYNC_BACKUP_LIMIT = 30


def production_refresh_inputs() -> tuple[dict[str, Any] | None, str, dict[str, Any] | None]:
    """Local staging seed, its revision and the last production baseline (read-only)."""
    with connection() as db:
        local_row = db.execute("SELECT seed_json, updated_at FROM planning_state WHERE state_key='default'").fetchone()
        base_row = db.execute("SELECT seed_json FROM production_sync_baseline WHERE state_key='production'").fetchone()
    return (_loads(local_row["seed_json"]) if local_row else None, local_row["updated_at"] if local_row else "",
            _loads(base_row["seed_json"]) if base_row else None)


def replace_planning_state_from_production(
    seed: dict[str, Any],
    source_updated_at: str,
    source_url: str,
    scenario_records: list[dict[str, Any]],
    expected: dict[str, Any] | None = None,
    choices: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Atomically apply a reviewed refresh.

    The local digest, revision and baseline digest are compared inside the
    write transaction; any difference rejects the write. The pre-change local
    seed is kept in production_sync_backup before anything is replaced.
    """
    from .production_merge import merge_production_refresh_reviewed, refresh_groups, resolve_refresh_choices, seed_digest
    validate_seed_area(seed)
    timestamp = now_iso()
    source_seed = seed
    with connection() as db:
        holiday_link = link_areas(db)
        begin_linked(db, holiday_link)
        local_row = db.execute("SELECT seed_json, updated_at FROM planning_state WHERE state_key='default'").fetchone()
        base_row = db.execute("SELECT seed_json FROM production_sync_baseline WHERE state_key='production'").fetchone()
        local_seed = _loads(local_row["seed_json"]) if local_row else None
        baseline_seed = _loads(base_row["seed_json"]) if base_row else None
        if expected is not None:
            if (expected.get("localDigest") != seed_digest(local_seed)
                    or expected.get("localUpdatedAt", "") != (local_row["updated_at"] if local_row else "")
                    or expected.get("baselineDigest") != seed_digest(baseline_seed)):
                raise RefreshPreviewStale("Staging verisi önizlemeden sonra değişti. Önizlemeyi yenileyip yeniden inceleyin.")
        resolved = resolve_refresh_choices(refresh_groups(source_seed, local_seed, baseline_seed), choices)
        seed = merge_production_refresh_reviewed(source_seed, local_seed, baseline_seed, resolved)
        backup_id = None
        if local_seed is not None:
            backup_id = f"refresh-backup-{uuid.uuid4()}"
            db.execute("INSERT INTO production_sync_backup VALUES(?,?,?,?,?,?)",
                       (backup_id, timestamp, local_row["updated_at"], source_updated_at, json.dumps(resolved), local_row["seed_json"]))
            stale = db.execute("SELECT id FROM production_sync_backup ORDER BY created_at DESC LIMIT -1 OFFSET ?", (PRODUCTION_SYNC_BACKUP_LIMIT,)).fetchall()
            if stale:
                db.executemany("DELETE FROM production_sync_backup WHERE id=?", [(row["id"],) for row in stale])
        if not same_holidays(seed.get("holidays"), (local_seed or {}).get("holidays")):
            publish_holidays(db, holiday_link, seed.get("holidays") or [], timestamp, "system:production-sync", "Üretim senkronizasyonu")
        refreshed_hash = state_hash(seed)
        serialized_seed = json.dumps(seed, ensure_ascii=False)
        db.execute("INSERT INTO production_sync_baseline VALUES('production',?) ON CONFLICT(state_key) DO UPDATE SET seed_json=excluded.seed_json",
                   (json.dumps(source_seed, ensure_ascii=False),))
        db.execute(
            """INSERT INTO planning_state(state_key,seed_json,updated_at,updated_by_id,updated_by_name) VALUES('default',?,?,?,?)
            ON CONFLICT(state_key) DO UPDATE SET seed_json=excluded.seed_json,updated_at=excluded.updated_at,
            updated_by_id=excluded.updated_by_id,updated_by_name=excluded.updated_by_name""",
            (serialized_seed, timestamp, "system:production-sync", "Üretim senkronizasyonu"),
        )
        history_entry = _insert_planning_history(
            db,
            seed,
            serialized_seed,
            timestamp,
            "production-sync",
            "system:production-sync",
            "Üretim senkronizasyonu",
        )
        archive_snapshot = _insert_production_archive_snapshot(db, seed, timestamp, "production-sync")
        _save_orders(db, list(seed.get("orders") or []), timestamp, replace=True)
        db.executemany(
            """INSERT OR IGNORE INTO scenarios(id,name,created_at,notes,inputs_json,result_json)
            VALUES(?,?,?,?,?,?)""",
            [(
                scenario["id"],
                scenario["name"],
                scenario["createdAt"],
                scenario["notes"],
                json.dumps(scenario["seed"], ensure_ascii=False),
                json.dumps(scenario["result"], ensure_ascii=False),
            ) for scenario in scenario_records],
        )
        db.execute(
            """INSERT INTO production_sync_state(sync_key,source_updated_at,imported_at,source_url)
            VALUES('production',?,?,?) ON CONFLICT(sync_key) DO UPDATE SET
            source_updated_at=excluded.source_updated_at,imported_at=excluded.imported_at,source_url=excluded.source_url""",
            (source_updated_at, timestamp, source_url),
        )
    scenario_records = scenarios()
    planning_record = {"seed": seed, "updatedAt": timestamp, "stateHash": refreshed_hash, "patchVersion": 1}
    return {
        "planningState": planning_record,
        "sourceUpdatedAt": source_updated_at,
        "importedAt": timestamp,
        "sourceUrl": source_url,
        "historyEntry": history_entry,
        "archiveSnapshot": archive_snapshot,
        "scenarios": scenario_records,
        "backupId": backup_id,
        "appliedChoices": resolved,
    }


def demand_import_history() -> list[dict[str, Any]]:
    with connection() as db:
        rows = db.execute(
            "SELECT id,imported_at,source_file,snapshot_date,dataset_json,summary_json FROM demand_import_history ORDER BY imported_at DESC LIMIT 20"
        ).fetchall()
    return [{
        "id": row["id"],
        "importedAt": row["imported_at"],
        "sourceFile": row["source_file"],
        "snapshotDate": row["snapshot_date"],
        "dataset": _loads(row["dataset_json"]),
        "summary": _loads(row["summary_json"]),
    } for row in rows]


def _demand_import_record(dataset):
    import re
    def part(value):
        return re.sub(r"[^a-zA-Z0-9_-]+", "-", str(value)).strip("-")[:70]
    weeks = dataset.get("weeks", [])
    products = dataset.get("products", [])
    return {
        "id": "demand-" + "-".join(part(dataset.get(key, "")) for key in ("snapshotDate", "importedAt", "sourceFile")),
        "importedAt": dataset.get("importedAt", ""),
        "sourceFile": dataset.get("sourceFile", ""),
        "snapshotDate": dataset.get("snapshotDate", ""),
        "dataset": dataset,
        "summary": {"productCount": len(products), "weekCount": len(weeks),
                    "firstWeek": weeks[0]["id"] if weeks else "", "lastWeek": weeks[-1]["id"] if weeks else "",
                    "totalDemand": sum(product.get("totalDemand", 0) for product in products)},
    }


def _insert_demand_import_history(db, dataset):
    record = _demand_import_record(dataset)
    # One immutable snapshot per accepted workbook. Later scope edits do not
    # rewrite the snapshot from which the planner can roll back.
    db.execute("""INSERT INTO demand_import_history(id,imported_at,source_file,snapshot_date,dataset_json,summary_json,created_at)
        VALUES(?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING""",
        (record["id"], record["importedAt"], record["sourceFile"], record["snapshotDate"],
         json.dumps(record["dataset"], ensure_ascii=False), json.dumps(record["summary"], ensure_ascii=False), now_iso()))
    db.execute("DELETE FROM demand_import_history WHERE id IN (SELECT id FROM demand_import_history ORDER BY imported_at DESC LIMIT -1 OFFSET 20)")


def save_demand_import_history(record: dict[str, Any]) -> dict[str, Any]:
    """Compatibility acknowledgement for old clients. The shared save owns history."""
    from fastapi import HTTPException
    with connection() as db:
        row = db.execute("SELECT * FROM demand_import_history WHERE id=?", (record["id"],)).fetchone()
        if row is None:
            raise HTTPException(409, "Önce resmi sipariş kaydının onaylanması gerekir.")
        stored = {"id": row["id"], "importedAt": row["imported_at"], "sourceFile": row["source_file"],
                  "snapshotDate": row["snapshot_date"], "dataset": _loads(row["dataset_json"]), "summary": _loads(row["summary_json"])}
        if stored != record:
            raise HTTPException(409, "Onaylanmış sipariş geçmişi değiştirilemez.")
        return stored


def scenarios() -> list[dict[str, Any]]:
    with connection() as db:
        rows = db.execute("SELECT s.* FROM scenarios s LEFT JOIN scenario_owners o ON o.scenario_id=s.id WHERE o.owner_id IS NULL OR o.shared=1 ORDER BY s.created_at DESC").fetchall()
    return [{"id": row["id"], "name": row["name"], "createdAt": row["created_at"], "notes": row["notes"], "seed": _loads(row["inputs_json"]), "result": _loads(row["result_json"])} for row in rows]


def scenario_record(scenario_id: str) -> dict[str, Any] | None:
    with connection() as db:
        row = db.execute("SELECT * FROM scenarios WHERE id=?", (scenario_id,)).fetchone()
    if row is None:
        return None
    return {"id": row["id"], "name": row["name"], "createdAt": row["created_at"], "notes": row["notes"], "seed": _loads(row["inputs_json"]), "result": _loads(row["result_json"])}


def revisions() -> list[dict[str, Any]]:
    with connection() as db:
        rows = db.execute("SELECT * FROM order_revisions ORDER BY approved_at DESC").fetchall()
    return [{"id": row["id"], "orderId": row["order_id"], "product": row["product"], "status": row["status"], "createdAt": row["created_at"], "approvedAt": row["approved_at"], "original": _loads(row["original_json"]), "requested": _loads(row["request_json"]), "impact": _loads(row["impact_json"]), "seed": _loads(row["seed_json"]), "result": _loads(row["result_json"])} for row in rows]


def app_update_record(db: sqlite3.Connection, update_id: str) -> dict[str, Any] | None:
    row = db.execute("SELECT * FROM app_updates WHERE id=?", (update_id,)).fetchone()
    if row is None:
        return None
    return {
        "id": row["id"],
        "title": row["title"],
        "bullets": _loads(row["bullets_json"]),
        "created_at": row["created_at"],
        "seen_at": row["seen_at"],
    }


def _feedback_area_migrations() -> dict[str, dict[str, list[str]]]:
    path = Path(__file__).resolve().parents[1] / "data" / "feedback-area-migrations.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _backfill_feedback_production_area(db: sqlite3.Connection) -> None:
    """Mark historical and ÇF-prefixed feedbacks as belonging to cubuk-filtre."""
    legacy = area_database_path(settings.database_path, "cubuk-filtre")
    legacy_ids: list[str] = []
    if legacy.exists():
        legacy_db = sqlite3.connect(legacy.resolve().as_uri() + "?mode=ro", uri=True)
        try:
            has_table = legacy_db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='feedbacks'"
            ).fetchone()
            if has_table:
                legacy_ids = [row[0] for row in legacy_db.execute("SELECT id FROM feedbacks").fetchall()]
        finally:
            legacy_db.close()
    cf_ids = sorted(set(_feedback_area_migrations()["feedback-production-area-v1"]["cubuk-filtre"]) | set(legacy_ids))
    placeholders = ",".join("?" for _ in cf_ids)
    db.execute(
        f"""
        UPDATE feedbacks
        SET production_area = 'cubuk-filtre'
        WHERE id IN ({placeholders})
           OR substr(body, 1, 3) = 'ÇF' || char(10)
           OR substr(body, 1, 4) = 'ÇF' || char(13) || char(10)
           OR substr(body, 1, 3) = 'ÇF '
           OR substr(body, 1, 12) = 'Çubuk Filtre'
        """,
        cf_ids,
    )


def migrate_feedback_production_area() -> None:
    """Apply each reviewed correction once. Never reclassify new feedback by text."""
    with connection(shared=True) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS platform_migrations (id TEXT PRIMARY KEY)")
        for migration, assignments in _feedback_area_migrations().items():
            if db.execute("SELECT 1 FROM platform_migrations WHERE id=?", (migration,)).fetchone():
                continue
            if migration == "feedback-production-area-v1":
                _backfill_feedback_production_area(db)
            else:
                for area, ids in assignments.items():
                    db.executemany("UPDATE feedbacks SET production_area=? WHERE id=?", [(area, key) for key in ids])
            db.execute("INSERT INTO platform_migrations (id) VALUES (?)", (migration,))


def merge_filter_platform_records() -> None:
    """Copy legacy area-wide platform records once, leaving the source intact."""
    legacy = area_database_path(settings.database_path, "cubuk-filtre")
    with connection(shared=True) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS platform_migrations (id TEXT PRIMARY KEY)")
        migration = "shared-feedback-and-updates-v1"
        if db.execute("SELECT 1 FROM platform_migrations WHERE id=?", (migration,)).fetchone():
            pass
        else:
            db.execute("ATTACH DATABASE ? AS legacy_platform", (legacy.resolve().as_uri() + "?mode=ro",))
            db.execute("""
                INSERT INTO app_updates (id, title, bullets_json, created_at, seen_at)
                SELECT id, title, bullets_json, created_at, seen_at FROM legacy_platform.app_updates WHERE 1
                ON CONFLICT(id) DO UPDATE SET seen_at=COALESCE(app_updates.seen_at, excluded.seen_at)
            """)
            db.execute("""
                INSERT INTO feedbacks (id, author_id, author_name, page_path, body, status, priority, production_area, created_at, updated_at, resolved_at, canceled_at)
                SELECT id, author_id, author_name, page_path, body, status, priority, 'cubuk-filtre', created_at, updated_at, resolved_at, canceled_at
                FROM legacy_platform.feedbacks WHERE 1
                ON CONFLICT(id) DO UPDATE SET body=excluded.body, status=excluded.status, priority=excluded.priority,
                    production_area=excluded.production_area,
                    updated_at=excluded.updated_at, resolved_at=excluded.resolved_at, canceled_at=excluded.canceled_at
                WHERE excluded.updated_at > feedbacks.updated_at
            """)
            db.execute("""
                INSERT INTO feedback_comments (id, feedback_id, author_id, author_name, body, created_at, updated_at)
                SELECT id, feedback_id, author_id, author_name, body, created_at, updated_at FROM legacy_platform.feedback_comments WHERE 1
                ON CONFLICT(id) DO UPDATE SET body=excluded.body, updated_at=excluded.updated_at
                WHERE excluded.updated_at > feedback_comments.updated_at
            """)
            db.execute("""
                INSERT INTO feedback_attachments (id, feedback_id, author_id, kind, original_name, content_type, size, storage_key, created_at)
                SELECT id, feedback_id, author_id, kind, original_name, content_type, size, storage_key, created_at
                FROM legacy_platform.feedback_attachments WHERE 1 ON CONFLICT(id) DO NOTHING
            """)
            db.execute("""
                INSERT INTO operation_requests (actor_id, kind, request_id, request_hash, result_json)
                SELECT actor_id, kind, request_id, request_hash, result_json FROM legacy_platform.operation_requests
                WHERE kind IN ('feedback', 'attachments') ON CONFLICT(actor_id, kind, request_id) DO NOTHING
            """)
            db.execute("INSERT INTO platform_migrations (id) VALUES (?)", (migration,))
    migrate_feedback_production_area()


def all_app_updates() -> list[dict[str, Any]]:
    with connection(shared=True) as db:
        rows = db.execute("SELECT id FROM app_updates ORDER BY created_at DESC").fetchall()
        return [record for row in rows if (record := app_update_record(db, row["id"])) is not None]


_APP_UPDATE_ID_RE = re.compile(r"[a-z0-9][a-z0-9-]{2,127}")
_APP_UPDATE_KEYS = frozenset({"id", "title", "bullets", "created_at"})


def load_shipped_app_updates(seed_path: Path | None = None) -> list[dict[str, Any]]:
    """Load and validate git-tracked release-note entries for 'Neler değişti?'."""
    path = seed_path if seed_path is not None else getattr(settings, "shipped_app_updates_path", None)
    if path is None or not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("app-updates.json kök değeri bir liste olmalıdır")
    entries: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for index, item in enumerate(raw):
        if not isinstance(item, dict) or frozenset(item.keys()) != _APP_UPDATE_KEYS:
            raise ValueError(f"app-updates.json[{index}] tam olarak id, title, bullets, created_at alanlarını içermelidir")
        update_id = item["id"]
        if not isinstance(update_id, str) or not _APP_UPDATE_ID_RE.fullmatch(update_id):
            raise ValueError(f"app-updates.json[{index}].id geçersiz: {update_id!r}")
        if update_id in seen_ids:
            raise ValueError(f"app-updates.json[{index}].id yineleniyor: {update_id!r}")
        seen_ids.add(update_id)
        if not isinstance(item["title"], str):
            raise ValueError(f"app-updates.json[{index}].title metin olmalıdır")
        title = item["title"].strip()
        if not (1 <= len(title) <= 180):
            raise ValueError(f"app-updates.json[{index}].title 1-180 karakter olmalıdır")
        raw_bullets = item["bullets"]
        if not isinstance(raw_bullets, list) or not (1 <= len(raw_bullets) <= 12):
            raise ValueError(f"app-updates.json[{index}].bullets 1-12 madde içermelidir")
        if any(not isinstance(bullet, str) for bullet in raw_bullets):
            raise ValueError(f"app-updates.json[{index}].bullets yalnızca metin içermelidir")
        bullets = [bullet.strip() for bullet in raw_bullets]
        if any(not (1 <= len(bullet) <= 500) for bullet in bullets):
            raise ValueError(f"app-updates.json[{index}].bullets maddeleri 1-500 karakter olmalıdır")
        if not isinstance(item["created_at"], str):
            raise ValueError(f"app-updates.json[{index}].created_at metin olmalıdır")
        created_at = item["created_at"].strip()
        parsed = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError(f"app-updates.json[{index}].created_at saat dilimi içermelidir")
        entries.append({"id": update_id, "title": title, "bullets": bullets, "created_at": created_at})
    return entries


def sync_shipped_app_updates(seed_path: Path | None = None) -> int:
    """Seed each shipped app update once so seen_at, edits and deletions persist."""
    entries = load_shipped_app_updates(seed_path)
    if not entries:
        return 0
    with connection(shared=True) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS platform_migrations (id TEXT PRIMARY KEY)")
        seeded = {
            row["id"]
            for row in db.execute("SELECT id FROM platform_migrations WHERE id LIKE 'shipped-app-update:%'").fetchall()
        }
        inserted = 0
        for entry in entries:
            marker = f"shipped-app-update:{entry['id']}"
            if marker in seeded:
                continue
            cursor = db.execute(
                "INSERT INTO app_updates(id, title, bullets_json, created_at, seen_at) VALUES(?, ?, ?, ?, NULL) "
                "ON CONFLICT(id) DO NOTHING",
                (entry["id"], entry["title"], json.dumps(entry["bullets"], ensure_ascii=False), entry["created_at"]),
            )
            db.execute("INSERT INTO platform_migrations(id) VALUES(?)", (marker,))
            seeded.add(marker)
            inserted += cursor.rowcount
    return inserted


def app_user_role(email: str) -> str | None:
    normalized = email.strip().lower()
    if not normalized:
        return None
    with connection(shared=True) as db:
        row = db.execute("SELECT role FROM app_user_roles WHERE email=?", (normalized,)).fetchone()
    return str(row["role"]) if row else None


def app_user_area_roles(email: str) -> dict[str, str]:
    normalized = email.strip().lower()
    if not normalized:
        return {}
    with connection(shared=True) as db:
        rows = db.execute(
            "SELECT area, role FROM app_user_area_roles WHERE email=?", (normalized,)
        ).fetchall()
    return {str(row["area"]): str(row["role"]) for row in rows}


def list_app_user_area_roles() -> list[dict[str, Any]]:
    with connection(shared=True) as db:
        rows = db.execute(
            """SELECT a.email, a.area, a.role, a.updated_at, u.role AS base_role
               FROM app_user_area_roles a LEFT JOIN app_user_roles u ON a.email=u.email
               ORDER BY a.email COLLATE NOCASE, a.area"""
        ).fetchall()
    grouped: dict[str, dict[str, Any]] = {}
    for row in rows:
        email = str(row["email"]).strip().lower()
        entry = grouped.setdefault(email, {"email": email, "baseRole": row["base_role"], "roles": {}, "updatedAt": str(row["updated_at"])})
        entry["roles"][str(row["area"])] = str(row["role"])
        if str(row["updated_at"]) > entry["updatedAt"]:
            entry["updatedAt"] = str(row["updated_at"])
    return list(grouped.values())


def set_app_user_area_role(email: str, assignment: str) -> None:
    """Replace both grants in one transaction. Keep the existing SQLite role encoding."""
    normalized = email.strip().lower()
    if not normalized or normalized.count("@") != 1 or not all(normalized.split("@")):
        raise ValueError("Geçerli bir e-posta adresi girin.")
    if assignment not in ("torna", "cubuk-filtre", "viewer", "default"):
        raise ValueError("Geçersiz alan yetkisi.")
    with connection(shared=True) as db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM app_user_roles WHERE email=? AND role='admin'", (normalized,)).fetchone():
            raise ValueError("Yönetici her iki alanda da tam yetkilidir.")
        db.execute("DELETE FROM app_user_area_roles WHERE email=?", (normalized,))
        if assignment != "default":
            timestamp = now_iso()
            db.executemany(
                "INSERT INTO app_user_area_roles(email, area, role, updated_at) VALUES(?, ?, ?, ?)",
                [(normalized, area, "operator" if area == assignment else "readonly", timestamp)
                 for area in ("torna", "cubuk-filtre")],
            )


def feedback_record(db: sqlite3.Connection, feedback_id: str) -> dict[str, Any] | None:
    row = db.execute("SELECT * FROM feedbacks WHERE id=?", (feedback_id,)).fetchone()
    if row is None:
        return None
    comments = [dict(item) for item in db.execute("SELECT * FROM feedback_comments WHERE feedback_id=? ORDER BY created_at", (feedback_id,)).fetchall()]
    attachments = []
    for item in db.execute("SELECT * FROM feedback_attachments WHERE feedback_id=? ORDER BY created_at", (feedback_id,)).fetchall():
        attachment = dict(item)
        attachment["url"] = f"/api/attachments/{attachment['id']}/content"
        attachments.append(attachment)
    record = dict(row)
    record["comments"] = comments
    record["attachments"] = attachments
    return record


def all_feedback() -> list[dict[str, Any]]:
    area = production_area.get()
    with connection(shared=True) as db:
        ids = [
            row["id"]
            for row in db.execute(
                "SELECT id FROM feedbacks WHERE production_area=? ORDER BY updated_at DESC",
                (area,),
            ).fetchall()
        ]
        return [record for feedback_id in ids if (record := feedback_record(db, feedback_id)) is not None]
