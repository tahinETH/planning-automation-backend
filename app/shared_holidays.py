"""One official holiday list for both production areas.

The list lives in the shared database. Each area's saved plan carries a copy,
because every planning calculation reads its own plan. A change made in either
area writes the list and both copies in one transaction, so they cannot differ.
"""
from __future__ import annotations

import json
import sqlite3
from typing import Any, NamedTuple

from .config import settings
from .production_area import area_available, area_database_path, production_area

OTHER = "other_area"


class HolidayLink(NamedTuple):
    """Schema names on the current connection. None means not reachable."""
    shared: str | None
    other: str | None


def same_holidays(left: Any, right: Any) -> bool:
    def rows(value):
        return [{**row, "workingShifts": row.get("workingShifts") or 0} if isinstance(row, dict) else row for row in value or []]
    return rows(left) == rows(right)


def link_areas(db: sqlite3.Connection) -> HolidayLink:
    """Attach the other area's database. Call before the transaction starts."""
    area = production_area.get()
    other_area = "cubuk-filtre" if area == "torna" else "torna"
    path = area_database_path(settings.database_path, other_area)
    attached = None
    # ATTACH would create a missing file, so only an existing workspace is linked.
    if path.is_file() and area_available(other_area):
        db.execute(f"ATTACH DATABASE ? AS {OTHER}", (str(path),))
        if db.execute(f"SELECT COUNT(*) FROM {OTHER}.sqlite_master WHERE type='table' AND name IN ('planning_state','planning_state_history','planning_write_audit')").fetchone()[0] == 3:
            attached = OTHER
    shared = "main" if area == "torna" else attached
    if shared and not db.execute(f"SELECT 1 FROM {shared}.sqlite_master WHERE type='table' AND name='shared_holidays'").fetchone():
        shared = None
    return HolidayLink(shared, attached)


def begin_linked(db: sqlite3.Connection, link: HolidayLink) -> None:
    """Lock both databases, always the shared one first, so two areas cannot deadlock."""
    db.execute("BEGIN")
    order = [link.shared, *(name for name in ("main", link.other) if name and name != link.shared)]
    for schema in filter(None, order):
        db.execute(f"UPDATE {schema}.planning_state SET state_key=state_key WHERE 0")


def changes_holidays(db: sqlite3.Connection, seed: dict[str, Any], delta: dict[str, Any] | None) -> bool:
    """Decide before locking whether this save needs the other area's database."""
    row = db.execute("SELECT json_extract(seed_json,'$.holidays') FROM planning_state WHERE state_key='default'").fetchone()
    if row is None:
        return True
    if delta is not None:
        return isinstance(delta, dict) and any("holidays" in (delta.get(key) or ()) for key in ("set", "remove", "arrays"))
    return not same_holidays(seed.get("holidays"), json.loads(row[0]) if row[0] else [])


def stored_holidays(db: sqlite3.Connection, link: HolidayLink) -> list | None:
    if not link.shared:
        return None
    row = db.execute(f"SELECT holidays_json FROM {link.shared}.shared_holidays WHERE id='default'").fetchone()
    return json.loads(row[0]) if row else None


def publish_holidays(db: sqlite3.Connection, link: HolidayLink, holidays: list, timestamp: str, actor_id: str, actor_name: str) -> None:
    """Save the list and give the other area's plan the same list."""
    if link.shared:
        db.execute(f"""INSERT INTO {link.shared}.shared_holidays(id,holidays_json,updated_at,updated_by_id,updated_by_name)
            VALUES('default',?,?,?,?) ON CONFLICT(id) DO UPDATE SET holidays_json=excluded.holidays_json,
            updated_at=excluded.updated_at,updated_by_id=excluded.updated_by_id,updated_by_name=excluded.updated_by_name""",
            (json.dumps(holidays, ensure_ascii=False), timestamp, actor_id, actor_name))
    if link.other:
        _apply(db, link.other, holidays, timestamp, actor_id, actor_name)


def _apply(db, schema, holidays, timestamp, actor_id, actor_name) -> bool:
    from .database import _insert_planning_audit, _insert_planning_history
    row = db.execute(f"SELECT seed_json,updated_at FROM {schema}.planning_state WHERE state_key='default'").fetchone()
    if row is None:
        return False
    seed = json.loads(row["seed_json"])
    if same_holidays(seed.get("holidays"), holidays):
        return False
    # Same result as editing a holiday on that area's own settings page: the
    # queue and production records stay; the plan must be run again.
    seed.update(holidays=holidays, planNeedsRecalculation=True)
    seed.pop("lastAutomaticPlan", None)
    seed.pop("planRunSequence", None)
    serialized = json.dumps(seed, ensure_ascii=False)
    db.execute(f"UPDATE {schema}.planning_state SET seed_json=?,updated_at=?,updated_by_id=?,updated_by_name=? WHERE state_key='default'",
               (serialized, timestamp, actor_id, actor_name))
    _insert_planning_history(db, seed, serialized, timestamp, prefix="shared-holidays", actor_id=actor_id, actor_name=actor_name, schema=schema)
    _insert_planning_audit(db, {"actorId": actor_id, "actorName": actor_name, "action": "shared-holidays", "mode": "planning",
        "currentRevision": row["updated_at"], "resultRevision": timestamp, "outcome": "saved", "changes": {}}, schema=schema)
    return True


def join_area_holidays() -> None:
    """At startup, create the list once and bring every open area's plan onto it.

    The first list is Piston's. Dates only Çubuk Filtre had are kept, so joining
    the two lists never loses a holiday.
    """
    from .database import connection, now_iso
    with connection() as db:
        link = link_areas(db)
        if link.shared != "main":
            return
        begin_linked(db, link)
        holidays = stored_holidays(db, link)
        if holidays is None:
            states = []
            for schema in filter(None, ("main", link.other)):
                row = db.execute(f"SELECT seed_json FROM {schema}.planning_state WHERE state_key='default'").fetchone()
                if row:
                    states.append(json.loads(row[0]).get("holidays") or [])
            if not any(states):
                return  # Nothing to share yet. The first holiday creates the list.
            holidays = list(states[0])
            known = {int(row["serial"]) for row in holidays}
            extra = [row for state in states[1:] for row in state if int(row["serial"]) not in known]
            if extra:
                holidays = sorted([*holidays, *extra], key=lambda row: row["serial"])
        timestamp, actor = now_iso(), ("system:shared-holidays", "Ortak resmi tatiller")
        _apply(db, "main", holidays, timestamp, *actor)
        if stored_holidays(db, link) is None:
            publish_holidays(db, link, holidays, timestamp, *actor)
        elif link.other:
            _apply(db, link.other, holidays, timestamp, *actor)
