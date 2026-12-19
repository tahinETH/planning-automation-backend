"""Resmi tatiller: one list, used by the plans of both production areas."""
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app import database
from app.auth import create_test_session
from app.config import settings
from app.main import app
from app.planning_delta import build_delta
from app.raw_materials import initial_raw_material_settings
from app.production_area import area_database_path, production_area

NEW_YEAR = {"name": "Yılbaşı Tatili", "serial": 46388, "workingShifts": 0}
EVE = {"name": "28 Ekim arifesi", "serial": 46323, "workingShifts": 1}
AREAS = ("torna", "cubuk-filtre")


@pytest.fixture(autouse=True)
def workspace(tmp_path, monkeypatch):
    monkeypatch.setitem(settings.__dict__, "database_path", tmp_path / "staging.sqlite")
    monkeypatch.setitem(settings.__dict__, "upload_dir", tmp_path / "uploads")


def headers(area, role="admin"):
    return {"Authorization": f"Bearer {create_test_session(settings.admin_password, role)}", "X-Production-Area": area}


def seed(area, holidays=()):
    return {"productionArea": area, "orders": [], "products": [], "machines": [], "preferences": [], "calendarEvents": [],
            "holidays": list(holidays), "manualBatches": [{"id": f"{area}-queue"}], "rawMaterialSettings": initial_raw_material_settings(), "productWeights": [],
            "lastAutomaticPlan": {"id": "run"}, "planNeedsRecalculation": False}


def read(client, area):
    return client.get("/api/planning-state", headers=headers(area)).json()


def put(client, area, holidays, role="admin"):
    state = read(client, area)
    return client.put("/api/planning-state", headers=headers(area, role),
                      json={"seed": {**state["seed"], "holidays": holidays}, "expectedUpdatedAt": state["updatedAt"]})


def store(area, value):
    """Place an existing workspace as an earlier version left it: no shared list."""
    token = production_area.set(area)
    try:
        database.init_database()
        with database.connection() as db:
            db.execute("INSERT INTO planning_state(state_key,seed_json,updated_at) VALUES('default',?,?)", (json.dumps(value), f"2026-12-01-{area}"))
    finally:
        production_area.reset(token)


def test_upgrade_gives_filter_the_piston_list_and_keeps_filter_only_dates():
    only_filter = {"name": "Bakım duruşu", "serial": 46200, "workingShifts": 0}
    store("torna", seed("torna", [EVE, NEW_YEAR]))
    store("cubuk-filtre", seed("cubuk-filtre", [only_filter, {**NEW_YEAR, "name": "Eski ad"}]))
    with TestClient(app) as client:
        for area in AREAS:
            state = read(client, area)["seed"]
            assert state["holidays"] == [only_filter, EVE, NEW_YEAR]
            # The queue stays; only the dates must be calculated again.
            assert state["manualBatches"] == [{"id": f"{area}-queue"}]
            assert state["planNeedsRecalculation"] is True and "lastAutomaticPlan" not in state
        revisions = [read(client, area)["updatedAt"] for area in AREAS]
    with TestClient(app) as client:
        assert [read(client, area)["updatedAt"] for area in AREAS] == revisions


def test_upgrade_leaves_the_piston_plan_untouched_when_filter_has_no_holidays():
    store("torna", seed("torna", [NEW_YEAR]))
    store("cubuk-filtre", seed("cubuk-filtre"))
    with TestClient(app) as client:
        piston = read(client, "torna")
        assert piston["updatedAt"] == "2026-12-01-torna" and piston["seed"]["planNeedsRecalculation"] is False
        assert read(client, "cubuk-filtre")["seed"]["holidays"] == [NEW_YEAR]


@pytest.mark.parametrize("editor,reader", [AREAS, AREAS[::-1]])
def test_add_edit_and_delete_in_either_area_reach_both_plans(editor, reader):
    for area in AREAS:
        store(area, seed(area))
    with TestClient(app) as client:
        for holidays in ([EVE], [{**EVE, "workingShifts": 2}, NEW_YEAR], [NEW_YEAR], []):
            before = read(client, reader)
            assert put(client, editor, holidays).status_code == 200
            after = read(client, reader)
            assert after["seed"]["holidays"] == read(client, editor)["seed"]["holidays"] == holidays
            assert after["seed"]["planNeedsRecalculation"] is True
            # A plan opened earlier in the other area can no longer overwrite the change.
            stale = client.put("/api/planning-state", headers=headers(reader), json={"seed": before["seed"], "expectedUpdatedAt": before["updatedAt"]})
            assert stale.status_code == 409
        history = client.get("/api/planning-state/history", headers=headers(reader)).json()
        assert history[0]["seed"]["holidays"] == []
    with TestClient(app) as client:
        assert read(client, reader)["seed"]["holidays"] == []


def test_delta_save_shares_and_a_replay_does_not_write_twice():
    for area in AREAS:
        store(area, seed(area))
    with TestClient(app) as client:
        state = read(client, "cubuk-filtre")
        payload = {"delta": build_delta(state["seed"], {**state["seed"], "holidays": [EVE]}), "baseHash": state["stateHash"],
                   "version": 1, "expectedUpdatedAt": state["updatedAt"], "transactionId": "holiday-1", "mode": "planning", "force": False}
        first = client.patch("/api/planning-state", headers=headers("cubuk-filtre"), json=payload)
        assert first.status_code == 200, first.text
        piston = read(client, "torna")
        assert piston["seed"]["holidays"] == [EVE]
        assert client.patch("/api/planning-state", headers=headers("cubuk-filtre"), json=payload).json()["replayed"] is True
        assert read(client, "torna") == piston


def test_rejected_or_failed_change_leaves_both_areas_as_they_were(monkeypatch):
    for area in AREAS:
        store(area, seed(area, [NEW_YEAR]))
    with TestClient(app, raise_server_exceptions=False) as client:
        before = [read(client, area) for area in AREAS]
        assert put(client, "cubuk-filtre", [], role="operator").status_code == 403
        def fail(*_, **__):
            raise RuntimeError("disk")
        monkeypatch.setattr(database, "_insert_production_archive_snapshot", fail)
        assert put(client, "cubuk-filtre", []).status_code == 500
        assert [read(client, area) for area in AREAS] == before


def test_other_saves_do_not_touch_the_other_area():
    for area in AREAS:
        store(area, seed(area, [NEW_YEAR]))
    with TestClient(app) as client:
        piston = read(client, "torna")
        state = read(client, "cubuk-filtre")
        changed = {**state["seed"], "products": [{"product": "F-1"}]}
        assert client.put("/api/planning-state", headers=headers("cubuk-filtre"), json={"seed": changed, "expectedUpdatedAt": state["updatedAt"]}).status_code == 200
        assert read(client, "torna") == piston


def test_new_filter_workspace_starts_with_the_shared_list():
    store("torna", seed("torna", [NEW_YEAR]))
    with TestClient(app) as client:
        fresh = {**seed("cubuk-filtre"), "manualBatches": []}
        saved = client.put("/api/planning-state", headers=headers("cubuk-filtre"), json={"seed": fresh, "expectedUpdatedAt": ""})
        assert saved.status_code == 200, saved.text
        assert saved.json()["seed"]["holidays"] == read(client, "cubuk-filtre")["seed"]["holidays"] == [NEW_YEAR]


def test_simultaneous_edits_in_both_areas_end_with_one_list():
    for area in AREAS:
        store(area, seed(area))
    with TestClient(app) as client:
        states = {area: read(client, area) for area in AREAS}
        def edit(area):
            return client.put("/api/planning-state", headers=headers(area), json={
                "seed": {**states[area]["seed"], "holidays": [{**EVE, "name": area}]}, "expectedUpdatedAt": states[area]["updatedAt"]}).status_code
        with ThreadPoolExecutor(2) as pool:
            assert sorted(pool.map(edit, AREAS)) == [200, 409]
        assert read(client, "torna")["seed"]["holidays"] == read(client, "cubuk-filtre")["seed"]["holidays"]


def test_piston_works_without_a_filter_workspace_and_does_not_create_one(monkeypatch):
    monkeypatch.setitem(settings.__dict__, "app_env", "production")
    monkeypatch.setitem(settings.__dict__, "enable_filter_production", False)
    store("torna", seed("torna"))
    with database.connection() as db:
        state = db.execute("SELECT seed_json,updated_at FROM planning_state").fetchone()
    database.save_planning_state({**json.loads(state[0]), "holidays": [NEW_YEAR]}, state[1], can_manage_settings=True)
    assert not area_database_path(settings.database_path, "cubuk-filtre").exists()
    with sqlite3.connect(settings.database_path) as db:
        assert json.loads(db.execute("SELECT holidays_json FROM shared_holidays").fetchone()[0]) == [NEW_YEAR]
