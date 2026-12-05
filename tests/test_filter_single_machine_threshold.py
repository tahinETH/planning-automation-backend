from __future__ import annotations

import copy
from io import BytesIO
import json
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient
from openpyxl import load_workbook
import pytest

from app import database as db
from app.auth import create_test_session
from app.data_package import build_data_package, parse_data_package
from app.main import app
from app.planning_delta import build_delta
from app.production_area import production_area
from app.ravi import knowledge


@pytest.fixture
def filter_workspace(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "settings", SimpleNamespace(database_path=tmp_path / "filter-smt.sqlite", upload_dir=tmp_path / "uploads"))
    db.init_database()
    token = production_area.set("cubuk-filtre")
    db.init_database()
    fixture = json.loads((Path(__file__).parent / "fixtures/filter-meeting.json").read_text())
    seed = copy.deepcopy(fixture["seed"])
    seed["filterSingleMachineThreshold"] = 100_000
    db.save_planning_state(
        seed,
        can_manage_settings=True,
        flow_settings_version=1,
        route_placement_version=1,
        production_split_version=1,
        process_wait_settings_version=1,
        stock_planning_version=1,
        monthly_planning_version=1,
    )
    try:
        yield TestClient(app)
    finally:
        production_area.reset(token)


@pytest.fixture
def piston_workspace(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "settings", SimpleNamespace(database_path=tmp_path / "piston-smt.sqlite", upload_dir=tmp_path / "uploads"))
    db.init_database()
    fixture = json.loads((Path(__file__).parent / "fixtures/collaboration.json").read_text())
    db.save_planning_state(
        fixture["seed"],
        can_manage_settings=True,
        flow_settings_version=1,
        route_placement_version=1,
        production_split_version=1,
        process_wait_settings_version=1,
    )
    return TestClient(app)


def write_state(client: TestClient, candidate: dict, *, area: str, role: str = "admin", method: str = "put", transaction_id: str = "smt-tx"):
    current = db.planning_state()
    payload = dict(
        expectedUpdatedAt=current["updatedAt"],
        mode="planning",
        flowSettingsVersion=1,
        routePlacementVersion=1,
        productionSplitVersion=1,
        processWaitSettingsVersion=1,
        stockPlanningVersion=1,
        monthlyPlanningVersion=1,
    )
    if method == "patch":
        payload.update(
            version=1,
            transactionId=transaction_id,
            baseHash=current["stateHash"],
            delta=build_delta(current["seed"], candidate),
        )
    else:
        payload["seed"] = candidate
    headers = {
        "Authorization": "Bearer " + create_test_session("test-password", role),
        "X-Production-Area": area,
    }
    return getattr(client, method)("/api/planning-state", json=payload, headers=headers)


@pytest.mark.parametrize("method", ["put", "patch"])
@pytest.mark.parametrize("value", [75_000, 0, 100_000])
def test_be_smt01_admin_can_save_and_reload_threshold(filter_workspace, method, value):
    seed = copy.deepcopy(db.planning_state()["seed"])
    seed["filterSingleMachineThreshold"] = value
    response = write_state(filter_workspace, seed, area="cubuk-filtre", role="admin", method=method, transaction_id=f"smt-admin-{method}-{value}")
    assert response.status_code == 200, response.text
    assert db.planning_state()["seed"]["filterSingleMachineThreshold"] == value

    # Reopen from DB and verify via GET
    headers = {
        "Authorization": "Bearer " + create_test_session("test-password", "admin"),
        "X-Production-Area": "cubuk-filtre",
    }
    loaded = filter_workspace.get("/api/planning-state", headers=headers)
    assert loaded.status_code == 200, loaded.text
    assert loaded.json()["seed"]["filterSingleMachineThreshold"] == value


@pytest.mark.parametrize("method", ["put", "patch"])
def test_be_smt02_non_admin_mutation_rejected_with_403(filter_workspace, method):
    before = db.planning_state()
    seed = copy.deepcopy(before["seed"])
    seed["filterSingleMachineThreshold"] = 50_000
    response = write_state(filter_workspace, seed, area="cubuk-filtre", role="operator", method=method, transaction_id=f"smt-nonadmin-{method}")
    assert response.status_code == 403, response.text
    assert db.planning_state()["seed"]["filterSingleMachineThreshold"] == 100_000


@pytest.mark.parametrize("bad_value", [-1, 1000.5, True, "100000", None])
def test_be_smt03_invalid_threshold_values_rejected_with_422(filter_workspace, bad_value):
    before = db.planning_state()
    seed = copy.deepcopy(before["seed"])
    seed["filterSingleMachineThreshold"] = bad_value
    response = write_state(filter_workspace, seed, area="cubuk-filtre", role="admin", method="put")
    assert response.status_code == 422, response.text
    assert db.planning_state()["seed"]["filterSingleMachineThreshold"] == 100_000


def test_be_smt04_piston_area_rejects_filter_single_machine_threshold_with_422(piston_workspace):
    before = db.planning_state()
    seed = copy.deepcopy(before["seed"])
    seed["filterSingleMachineThreshold"] = 100_000
    response = write_state(piston_workspace, seed, area="torna", role="admin", method="put")
    assert response.status_code == 422, response.text
    assert "filterSingleMachineThreshold" not in db.planning_state()["seed"]


def test_be_smt05_legacy_cubuk_filtre_seed_without_field_accepted(filter_workspace):
    seed = copy.deepcopy(db.planning_state()["seed"])
    seed.pop("filterSingleMachineThreshold", None)
    response = write_state(filter_workspace, seed, area="cubuk-filtre", role="admin", method="put")
    assert response.status_code == 200, response.text
    assert "filterSingleMachineThreshold" not in db.planning_state()["seed"]


@pytest.mark.parametrize("threshold", [75_000, 0])
def test_be_smt06_settings_excel_package_round_trip_preserves_threshold(threshold):
    settings = {
        "productionArea": "cubuk-filtre",
        "filterWaitShifts": 1,
        "filterQualityShifts": 1,
        "filterSingleMachineThreshold": threshold,
        "holidays": [],
        "calendarEvents": [],
        "setupSettings": {"model": "product-family", "shiftHours": 8},
        "machines": [],
    }
    content = build_data_package("settings", settings)
    workbook = load_workbook(BytesIO(content))
    general_rows = dict(list(workbook["Genel Ayarlar"].values)[1:])
    assert general_rows["Tek tezgah sipariş eşiği (adet)"] == threshold
    parsed = parse_data_package(content, "settings")
    assert parsed["filterSingleMachineThreshold"] == threshold


def test_be_smt07_ravi_topic_documents_single_machine_threshold():
    topic = knowledge.read_topic("cubuk-filtre")
    assert "Tek tezgah sipariş eşiği" in topic["body"]
    assert "100.000" in topic["body"]
    assert "Torna, GTM, Çap Taşlama, Form Taşlama ve Ölçme" in topic["body"]
    assert "Çubuk Filtre → Parametreler → Prosesler → Tek tezgah sipariş eşiği" in topic["userSources"]
