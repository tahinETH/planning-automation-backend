import copy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from app import database as db
from app.auth import create_test_session, current_user
from app.main import app
from app.planning_delta import build_delta
from fastapi.security import HTTPAuthorizationCredentials


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "settings", SimpleNamespace(database_path=tmp_path / "roles.sqlite", upload_dir=tmp_path / "uploads"))
    db.init_database()
    fixture = json.loads((Path(__file__).parent / "fixtures/collaboration.json").read_text())
    fixture["seed"]["holidays"] = [{"serial": 46300, "name": "Reviewed holiday", "workingShifts": 0}]
    db.save_planning_state(fixture["seed"], can_manage_settings=True, flow_settings_version=1, route_placement_version=1, production_split_version=1, process_wait_settings_version=1)
    return TestClient(app)


def write(client, candidate, role="planner", method="patch", transaction_id="role-check"):
    current = db.planning_state()
    payload = dict(expectedUpdatedAt=current["updatedAt"], mode="planning", flowSettingsVersion=1, routePlacementVersion=1, productionSplitVersion=1, processWaitSettingsVersion=1, stockPlanningVersion=1, monthlyPlanningVersion=1)
    if method == "patch":
        payload.update(version=1, transactionId=transaction_id, baseHash=current["stateHash"], delta=build_delta(current["seed"], candidate))
    else:
        payload["seed"] = candidate
    return getattr(client, method)("/api/planning-state", json=payload, headers={"Authorization": "Bearer " + create_test_session("test-password", role)})


@pytest.mark.parametrize("method", ["put", "patch"])
@pytest.mark.parametrize("change", ["parameter", "eligibility", "drilling-eligibility", "deburring-eligibility", "shift", "process-shift", "order", "order-add", "order-clear", "new-type", "holiday-shift"])
def test_role01_user_can_save_reviewed_inputs_without_changing_production(workspace, method, change):
    original = db.planning_state()
    seed = copy.deepcopy(original["seed"])
    if change == "parameter": seed["products"][0]["shiftRate"] += 1
    if change == "eligibility":
        product = seed["products"][0]
        machine = seed["machines"][-1]
        product["eligibleMachines"] = list(dict.fromkeys([*product.get("eligibleMachines", []), machine["id"]]))
        product["alternativeMachines"] = list(product["eligibleMachines"])
        machine["rates"][product["product"]] = 1800
    if change == "drilling-eligibility":
        drilling = next(proc for proc in seed["processMasterData"]["products"][0]["processes"] if proc["process"] == "drilling")
        drilling["resourcePriority"] = ["D-02", "D-01"]
        drilling["inactiveResourceIds"] = ["D-01"]
        drilling["unitsPerShift"] = {"D-02": 793, "D-01": 1586}
    if change == "deburring-eligibility":
        deburring = next(proc for prod in seed["processMasterData"]["products"] for proc in prod["processes"] if proc["process"] == "deburring")
        deburring["resourcePriority"] = ["B-01-S2", "B-01-S1"]
        deburring["inactiveResourceIds"] = ["B-01-S1"]
        deburring["unitsPerShift"] = {"B-01-S2": 1338, "B-01-S1": 1338}
    if change == "shift": seed["machines"][0]["shiftFactor"] = 2
    if change == "process-shift": seed["processMasterData"]["resources"][0]["defaultShifts"] = 1
    if change == "order": seed["orders"][0]["quantity"] += 20
    if change == "order-add": seed["orders"].append({**seed["orders"][0], "id": "new-planner-order", "quantity": 75})
    if change == "order-clear": seed["orders"] = []
    if change == "new-type": seed["products"].append({"product": "NEW-ROLE", "batchSize": 0, "source": "Web Parametreleri"})
    if change == "holiday-shift": seed["calendarEvents"].append(dict(id="holiday-shift", machineId=seed["machines"][0]["id"], kind="shift", name="Holiday work", start=46300, end=46300, shiftCount=2))
    response = write(workspace, seed, method=method)
    assert response.status_code == 200, response.text
    saved = db.planning_state()["seed"]
    for field in ("manualBatches", "productionHistory", "wipLots", "wipMovements", "processCurrentJobs", "productionInterruptions"):
        assert saved.get(field) == original["seed"].get(field)
    db.init_database()
    assert db.planning_state()["seed"] == saved


@pytest.mark.parametrize("method", ["put", "patch"])
@pytest.mark.parametrize("change", ["holiday", "maintenance", "ordinary-calendar", "setup", "weights", "stock", "delete-type", "machine-name", "machine-window", "new-machine", "route", "gkm-rate", "drilling-setup", "drilling-invalid-resource", "drilling-zero-rate", "product-group"])
def test_role02_user_cannot_change_admin_configuration_even_with_an_allowed_edit(workspace, method, change):
    original = db.planning_state()
    seed = copy.deepcopy(original["seed"])
    seed["orders"][0]["quantity"] += 1
    if change == "holiday": seed["holidays"] = []
    if change == "maintenance": seed["calendarEvents"].append(dict(id="maintenance", machineId=seed["machines"][0]["id"], kind="maintenance", name="Maintenance", start=46300, end=46300, shiftCount=0))
    if change == "ordinary-calendar": seed["calendarEvents"].append(dict(id="ordinary", machineId=seed["machines"][0]["id"], kind="shift", name="Ordinary day", start=46301, end=46301, shiftCount=2))
    if change == "setup": seed["setupSettings"]["sameDiameterHours"] += 1
    if change == "weights": seed["productWeights"] = []
    if change == "stock": seed["openingStock"] = {"R902745116": 100}
    if change == "delete-type": seed["products"] = []
    if change == "machine-name": seed["machines"][0]["name"] = "Changed"
    if change == "machine-window": seed["machines"][0]["planEnd"] += 1
    if change == "new-machine": seed["machines"].append({**seed["machines"][0], "id": "NEW-MACHINE"})
    if change == "route": seed["processMasterData"]["products"][0]["route"] = ["turning"]
    if change == "gkm-rate":
        gkm = next(proc for proc in seed["processMasterData"]["products"][0]["processes"] if proc["process"] == "gkm")
        gkm["unitsPerShift"] = {**gkm["unitsPerShift"], "V-01": 9999}
    if change == "drilling-setup":
        drilling = next(proc for proc in seed["processMasterData"]["products"][0]["processes"] if proc["process"] == "drilling")
        drilling["setupKey"] = "Ø9,9"
    if change == "drilling-invalid-resource":
        drilling = next(proc for proc in seed["processMasterData"]["products"][0]["processes"] if proc["process"] == "drilling")
        drilling["resourcePriority"] = ["V-01"]
        drilling["unitsPerShift"] = {"V-01": 1000}
    if change == "drilling-zero-rate":
        drilling = next(proc for proc in seed["processMasterData"]["products"][0]["processes"] if proc["process"] == "drilling")
        drilling["resourcePriority"] = ["D-01"]
        drilling["unitsPerShift"] = {"D-01": 0}
    if change == "product-group":
        seed["processMasterData"]["products"][0]["productGroup"] = "changed-group"
    response = write(workspace, seed, method=method)
    assert response.status_code == 403, response.text
    assert db.planning_state() == original


def test_role03_holiday_override_keeps_surrounding_calendar_and_maintenance(workspace):
    seed = db.planning_state()["seed"]
    machine = seed["machines"][0]["id"]
    seed["calendarEvents"] = [dict(id="range", machineId=machine, kind="shift", name="Existing", start=46299, end=46301, shiftCount=1), dict(id="maintenance", machineId=machine, kind="maintenance", name="Maintenance", start=46300, end=46300, shiftCount=0)]
    assert write(workspace, seed, "admin", "put").status_code == 200
    candidate = copy.deepcopy(seed)
    candidate["calendarEvents"] = [dict(seed["calendarEvents"][0], end=46299), dict(seed["calendarEvents"][0], id="tail", start=46301), seed["calendarEvents"][1], dict(id="holiday", machineId=machine, kind="shift", name="Holiday", start=46300, end=46300, shiftCount=3)]
    response = write(workspace, candidate)
    assert response.status_code == 200, response.text
    assert db.planning_state()["seed"]["calendarEvents"][2] == seed["calendarEvents"][1]


@pytest.mark.parametrize("method", ["put", "patch"])
def test_mgmt_role02_planner_can_preview_and_save_official_customer_excel(workspace, method):
    from test_order_import import confirmed_overview_bytes
    original = db.planning_state()
    headers = {"Authorization": "Bearer " + create_test_session("test-password", "planner")}
    response = workspace.post("/api/order-imports/preview", files={"file": ("customer.xlsx", confirmed_overview_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}, headers=headers)
    assert response.status_code == 200, response.text
    preview = response.json()
    seed = copy.deepcopy(original["seed"])
    seed["customerDemand"] = {key: preview[key] for key in ("format", "calculationModel", "sheetName", "snapshotDate", "baselineLabel", "baselineDueDate", "weeks", "products")}
    seed["customerDemand"].update(sourceFile="customer.xlsx", importedAt="2026-11-11T09:00:00.000Z",
        activeScope={"startWeekId": preview["weeks"][0]["id"], "endWeekId": preview["weeks"][-1]["id"]})
    seed["orderCatalog"] = [row["product"] for row in preview["products"]]
    seed["orderCatalogName"] = "customer.xlsx"
    template = seed["orders"][0]
    seed["orders"] = [{**template, "id": f"import-{index}", "product": row["product"], "quantity": row["quantity"]} for index, row in enumerate(preview["rows"])]
    seed["planNeedsRecalculation"] = True
    saved_response = write(workspace, seed, method=method)
    assert saved_response.status_code == 200, saved_response.text
    saved = db.planning_state()["seed"]
    assert saved["customerDemand"] == seed["customerDemand"]
    assert [(row["product"], row["quantity"]) for row in saved["orders"]] == [(row["product"], row["quantity"]) for row in preview["rows"]]
    for field in ("machines", "processMasterData", "openingStock", "manualBatches", "productionHistory", "wipLots", "processCurrentJobs"):
        assert saved.get(field) == original["seed"].get(field)
    db.init_database()
    assert db.planning_state()["seed"] == saved


def test_role04_clerk_role_does_not_remove_database_admin_override(workspace):
    token = create_test_session("test-password", "user")
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
    assert current_user(credentials).role == "viewer"
    assert current_user(credentials).can_publish_plan is False
    with db.connection(shared=True) as connection:
        connection.execute("INSERT INTO app_user_roles(email,role,updated_at) VALUES(?,?,?)", ("user@example.com", "operator", "2026-11-30"))
    assert current_user(credentials).role == "planner"
    assert current_user(credentials).is_admin is False
    assert current_user(credentials).can_publish_plan is True
    with db.connection(shared=True) as connection:
        connection.execute("UPDATE app_user_roles SET role=? WHERE email=?", ("admin", "user@example.com"))
    assert current_user(credentials).role == "admin"
    assert current_user(credentials).is_admin is True
    assert current_user(credentials).can_publish_plan is True


@pytest.mark.parametrize("method", ["put", "patch"])
def test_role07_legacy_operator_gets_piston_planner_rights_and_cannot_change_admin_settings(workspace, method):
    original = db.planning_state()
    allowed = copy.deepcopy(original["seed"])
    allowed["orders"][0]["quantity"] += 15
    assert write(workspace, allowed, role="operator", method=method, transaction_id="op-allowed").status_code == 200

    current = db.planning_state()
    blocked = copy.deepcopy(current["seed"])
    blocked["setupSettings"]["sameDiameterHours"] += 1
    assert write(workspace, blocked, role="operator", method=method, transaction_id="op-blocked").status_code == 403
    assert db.planning_state() == current

    op_headers = {"Authorization": "Bearer " + create_test_session("test-password", "operator")}
    assert workspace.get("/api/me", headers=op_headers).json()["role"] == "planner"
    assert workspace.post("/api/app-updates", headers=op_headers, json={"title": "Denied", "bullets": ["Denied"]}).status_code == 403
    assert workspace.post("/api/production-sync/pull", headers=op_headers).status_code == 403
    assert workspace.post("/api/data-packages/export", headers=op_headers, json={"scope": "settings", "data": {}}).status_code == 403
    assert workspace.post("/api/data-packages/export", headers=op_headers, json={"scope": "complete", "data": {}}).status_code == 403


def test_role08_init_database_migrates_legacy_app_user_roles_constraint(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "settings", SimpleNamespace(database_path=tmp_path / "legacy-roles.sqlite", upload_dir=tmp_path / "uploads"))
    with db.connection(shared=True) as conn:
        conn.executescript(
            """
            CREATE TABLE app_user_roles (
              email TEXT PRIMARY KEY COLLATE NOCASE,
              role TEXT NOT NULL CHECK(role IN ('admin','user')),
              updated_at TEXT NOT NULL
            );
            INSERT INTO app_user_roles VALUES ('admin@example.test', 'admin', '2026-11-01');
            INSERT INTO app_user_roles VALUES ('legacy@example.test', 'user', '2026-11-01');
            """
        )
    db.init_database()
    assert db.app_user_role("admin@example.test") == "admin"
    assert db.app_user_role("legacy@example.test") == "user"
    with db.connection(shared=True) as conn:
        conn.execute("INSERT INTO app_user_roles VALUES ('erdinc@example.test', 'operator', '2026-11-30')")
        conn.execute("INSERT INTO app_user_roles VALUES ('berkay@example.test', 'viewer', '2026-11-30')")
    assert db.app_user_role("erdinc@example.test") == "operator"
    assert db.app_user_role("berkay@example.test") == "viewer"


@pytest.mark.parametrize("fail_commit", [False, True])
def test_role05_manual_receipt_is_atomic_actor_owned_and_retries_once(workspace, fail_commit):
    from app.planning_delta import state_hash
    original = db.planning_state()
    seed = original["seed"]
    body = {"requestId": "reviewed-receipt", "expectedBasis": state_hash({**seed, "chargeJourneyNotes": [], "planningEvents": []}),
        "command": {"kind": "recordManualArchiveReceipt", "args": [{"id": "manual-100", "product": seed["products"][0]["product"], "process": "drilling", "quantity": 100, "reason": "Verified extra physical pieces"}]}}
    headers = {"Authorization": "Bearer " + create_test_session("test-password", "planner")}
    if fail_commit:
        with db.connection() as connection:
            connection.execute("CREATE TRIGGER fail_receipt BEFORE INSERT ON production_commands BEGIN SELECT RAISE(ABORT, 'receipt failure'); END")
        with pytest.raises(Exception, match="receipt failure"):
            workspace.post("/api/production/commands", json=body, headers=headers)
        assert db.planning_state() == original
        return
    first = workspace.post("/api/production/commands", json=body, headers=headers)
    assert first.status_code == 200, first.text
    saved = db.planning_state()
    entry = next(row for row in saved["seed"]["productionHistory"] if row["id"] == "manual-100")
    lot = next(row for row in saved["seed"]["wipLots"] if row["sourceHistoryEntryId"] == "manual-100")
    assert entry["manualReceipt"]["actorId"] == "test-planner"
    assert entry["manualReceipt"].get("productionDate") is None
    from app.ravi.tools import Inspect, inspect_state
    inspected = inspect_state(saved, Inspect(collection="production", query="manual-100"))["rows"][0]
    assert inspected["completedAt"] is None and inspected["Üretim tarihi"] == "Bilinmiyor"
    assert inspected["Kayıt zamanı"] == entry["manualReceipt"]["recordedAt"]
    assert lot["completedSteps"] == [] and lot["availableQuantity"] == 100
    assert saved["seed"]["manualBatches"] == seed["manualBatches"]
    assert saved["seed"]["machines"] == seed["machines"]
    retry = workspace.post("/api/production/commands", json=body, headers=headers)
    assert retry.status_code == 200 and retry.json()["replayed"]
    assert db.planning_state() == saved
    db.init_database()
    assert db.planning_state() == saved


@pytest.mark.parametrize("method", ["put", "patch"])
def test_role_tip_unused_materialless_type_deletion_requires_admin(workspace, method):
    seed = copy.deepcopy(db.planning_state()["seed"])
    seed["products"].append({"product": "UNUSED-ROLE-TIP", "batchSize": 0, "source": "Web Parametreleri"})
    assert write(workspace, seed, "admin", "put").status_code == 200
    current = db.planning_state()
    removed = copy.deepcopy(current["seed"])
    removed["products"] = [row for row in removed["products"] if row["product"] != "UNUSED-ROLE-TIP"]
    response = write(workspace, removed, "planner", method)
    assert response.status_code == 403
    assert db.planning_state() == current
    response = write(workspace, removed, "admin", method)
    assert response.status_code == 200, response.text
    assert all(row["product"] != "UNUSED-ROLE-TIP" for row in db.planning_state()["seed"]["products"])


@pytest.mark.parametrize("method", ["put", "patch"])
def test_role06_planner_can_save_process_stock_settings_while_admin_fields_stay_blocked(workspace, method):
    original = db.planning_state()
    seed = copy.deepcopy(original["seed"])
    seed["processStockSettings"] = {
        "version": 1,
        "limits": [
            {"groupId": "turning-end", "min": 7372, "max": 20412},
            {"groupId": "drilling-end", "min": 5671, "max": 11340},
            {"groupId": "visual-front", "min": 5671, "max": 14742},
            {"groupId": "warehouse", "min": 56702, "max": 113402},
        ],
        "scrap": [],
        "openingDate": "2026-11-25",
        "opening": [{"groupId": "turning-end", "product": seed["products"][0]["product"], "quantity": 500}],
    }
    response = write(workspace, seed, "planner", method)
    assert response.status_code == 200, response.text
    assert db.planning_state()["seed"]["processStockSettings"]["opening"][0]["quantity"] == 500


@pytest.fixture
def cubuk_filtre_workspace(tmp_path, monkeypatch):
    from app.production_area import production_area

    monkeypatch.setattr(db, "settings", SimpleNamespace(database_path=tmp_path / "filter-roles.sqlite", upload_dir=tmp_path / "uploads"))
    db.init_database()
    db.set_app_user_area_role("operator@example.com", "cubuk-filtre")
    token = production_area.set("cubuk-filtre")
    db.init_database()
    fixture = json.loads((Path(__file__).parent / "fixtures/filter-meeting.json").read_text())
    seed = copy.deepcopy(fixture["seed"])
    seed["manualBatches"] = []
    seed["wipLots"] = []
    seed["productionHistory"] = []
    seed["processCurrentJobs"] = []
    seed["processOperationOverrides"] = []
    for machine in seed["machines"]:
        machine["currentJob"] = {**machine["currentJob"], "product": "", "workOrder": "", "quantity": 0, "remainingQuantity": 0, "originalQuantity": 0}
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


def write_filter(client, candidate, role="operator", method="put", transaction_id="cf-role-check"):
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
        payload.update(version=1, transactionId=transaction_id, baseHash=current["stateHash"], delta=build_delta(current["seed"], candidate))
    else:
        payload["seed"] = candidate
    return getattr(client, method)(
        "/api/planning-state",
        json=payload,
        headers={
            "Authorization": "Bearer " + create_test_session("test-password", role),
            "X-Production-Area": "cubuk-filtre",
        },
    )


@pytest.mark.parametrize("method", ["put", "patch"])
@pytest.mark.parametrize(
    "process",
    ["gtm", "diameter-grinding", "form-grinding", "measuring", "milling", "final-inspection", "filter-visual"],
)
def test_be_ap01_non_admin_can_toggle_and_reorder_all_cubuk_filtre_downstream_processes(cubuk_filtre_workspace, method, process):
    seed = copy.deepcopy(db.planning_state()["seed"])
    entry = next(p for p in seed["processMasterData"]["products"][0]["processes"] if p["process"] == process)
    original_priority = list(entry["resourcePriority"])
    assert len(original_priority) >= 2
    reordered = [original_priority[1], original_priority[0], *original_priority[2:]]
    entry["resourcePriority"] = reordered
    entry["inactiveResourceIds"] = [original_priority[0]]

    response = write_filter(cubuk_filtre_workspace, seed, role="operator", method=method, transaction_id=f"be-ap01-{process}-{method}")
    assert response.status_code == 200, response.text
    saved_entry = next(p for p in db.planning_state()["seed"]["processMasterData"]["products"][0]["processes"] if p["process"] == process)
    assert saved_entry["resourcePriority"] == reordered
    assert saved_entry["inactiveResourceIds"] == [original_priority[0]]


def test_be_ap02_non_admin_allows_untouched_zero_rate_but_rejects_edited_zero_rate(cubuk_filtre_workspace):
    # Admin seeds a product process with an untouched 0 rate on CFV-04 (like workbook 2.433.084.061)
    seeded = copy.deepcopy(db.planning_state()["seed"])
    visual = next(p for p in seeded["processMasterData"]["products"][0]["processes"] if p["process"] == "filter-visual")
    visual["unitsPerShift"]["CFV-04"] = 0
    assert write_filter(cubuk_filtre_workspace, seeded, role="admin", method="put").status_code == 200

    # Non-admin toggles CFV-01 passive while leaving CFV-04 untouched at 0 -> allowed
    toggle = copy.deepcopy(db.planning_state()["seed"])
    toggle_visual = next(p for p in toggle["processMasterData"]["products"][0]["processes"] if p["process"] == "filter-visual")
    toggle_visual["inactiveResourceIds"] = ["CFV-01"]
    ok = write_filter(cubuk_filtre_workspace, toggle, role="operator", method="put")
    assert ok.status_code == 200, ok.text
    saved_visual = next(p for p in db.planning_state()["seed"]["processMasterData"]["products"][0]["processes"] if p["process"] == "filter-visual")
    assert saved_visual["inactiveResourceIds"] == ["CFV-01"]
    assert saved_visual["unitsPerShift"]["CFV-04"] == 0

    # Non-admin edits an existing positive rate (CFV-02) to 0 -> rejected 403
    before = db.planning_state()
    bad = copy.deepcopy(before["seed"])
    bad_visual = next(p for p in bad["processMasterData"]["products"][0]["processes"] if p["process"] == "filter-visual")
    bad_visual["unitsPerShift"]["CFV-02"] = 0
    rejected = write_filter(cubuk_filtre_workspace, bad, role="operator", method="put")
    assert rejected.status_code == 403, rejected.text
    assert db.planning_state() == before


def test_be_ap03_non_admin_deactivate_parameters_command_on_cubuk_filtre_downstream_succeeds(tmp_path, monkeypatch):
    from app.planning_delta import state_hash
    from app.production_area import production_area

    monkeypatch.setattr(db, "settings", SimpleNamespace(database_path=tmp_path / "filter-deact.sqlite", upload_dir=tmp_path / "uploads"))
    db.init_database()
    db.set_app_user_area_role("operator@example.com", "cubuk-filtre")
    token = production_area.set("cubuk-filtre")
    db.init_database()
    fixture = json.loads((Path(__file__).parent / "fixtures/filter-meeting.json").read_text())
    seed = copy.deepcopy(fixture["seed"])
    seed["wipLots"] = []
    seed["productionHistory"] = []
    for machine in seed["machines"]:
        machine["currentJob"] = {**machine["currentJob"], "product": "", "workOrder": "", "quantity": 0, "remainingQuantity": 0, "originalQuantity": 0}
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
        client = TestClient(app)
        world = db.planning_state()
        candidate = copy.deepcopy(world["seed"])
        measuring = next(p for p in candidate["processMasterData"]["products"][0]["processes"] if p["process"] == "measuring")
        measuring["inactiveResourceIds"] = ["ME-01"]
        candidate["planNeedsRecalculation"] = True

        signature = json.dumps(
            [["measuring:scenario-2", "ME-01", 500, 46340.299131, 46342.08786, False]],
            separators=(",", ":"),
        )
        expected_basis = state_hash({**world["seed"], "chargeJourneyNotes": [], "planningEvents": []})
        body = {
            "requestId": "be-ap03-measuring-deact",
            "expectedBasis": expected_basis,
            "command": {
                "kind": "deactivateParameters",
                "args": [
                    {
                        "targets": [{"target": {"process": "measuring", "product": "F.00V.C15.100", "resourceId": "ME-01"}, "signature": signature}],
                        "decisions": [
                            {"key": "measuring:scenario-2", "kind": "release-to-automatic"},
                        ],
                        "delta": build_delta(world["seed"], candidate),
                    }
                ],
            },
        }
        headers = {
            "Authorization": "Bearer " + create_test_session("test-password", "operator"),
            "X-Production-Area": "cubuk-filtre",
        }
        response = client.post("/api/production/commands", json=body, headers=headers)
        assert response.status_code == 200, response.text
        saved_measuring = next(p for p in db.planning_state()["seed"]["processMasterData"]["products"][0]["processes"] if p["process"] == "measuring")
        assert saved_measuring["inactiveResourceIds"] == ["ME-01"]
        overrides = [o for o in db.planning_state()["seed"].get("processOperationOverrides", []) if o.get("process") == "measuring"]
        assert len(overrides) == 1
        assert overrides[0].get("routeMode") == "automatic"
    finally:
        production_area.reset(token)


@pytest.mark.parametrize("method", ["put", "patch"])
@pytest.mark.parametrize(
    "field",
    ["setupMinutesByResource", "handlingMinutes", "route", "planningStrategies", "processMaxBatchSizes"],
)
def test_be_ap04_non_admin_cannot_edit_protected_cubuk_filtre_admin_fields(cubuk_filtre_workspace, method, field):
    original = db.planning_state()
    seed = copy.deepcopy(original["seed"])
    master = seed["processMasterData"]
    product_master = master["products"][0]
    milling = next(p for p in product_master["processes"] if p["process"] == "milling")
    if field == "setupMinutesByResource":
        milling["setupMinutesByResource"] = {**(milling.get("setupMinutesByResource") or {}), "M-01": 999}
    elif field == "handlingMinutes":
        milling["handlingMinutes"] = (milling.get("handlingMinutes") or 30) + 15
    elif field == "route":
        product_master["route"] = ["turning", "milling"]
    elif field == "planningStrategies":
        master["planningStrategies"] = {**(master.get("planningStrategies") or {}), "milling": "campaign"}
    elif field == "processMaxBatchSizes":
        master["processMaxBatchSizes"] = {**(master.get("processMaxBatchSizes") or {}), "form-grinding": 5000}

    response = write_filter(cubuk_filtre_workspace, seed, role="operator", method=method, transaction_id=f"be-ap04-{field}-{method}")
    assert response.status_code == 403, response.text
    assert db.planning_state() == original


def test_be_ap05_non_admin_parameter_sheet_import_allows_cubuk_filtre_downstream_and_rejects_zero_active(cubuk_filtre_workspace):
    from io import BytesIO
    from openpyxl import load_workbook
    from app.parameter_sheet import build_parameter_sheet

    seed = db.planning_state()["seed"]
    pkg = {
        "productionArea": "cubuk-filtre",
        "products": seed["products"],
        "preferences": seed.get("preferences", []),
        "restrictions": seed.get("restrictions", []),
        "machineRates": [{"id": m["id"], "rates": m.get("rates", {})} for m in seed["machines"]],
        "processMasterData": seed["processMasterData"],
    }
    sheet_bytes = build_parameter_sheet(pkg)

    def edit_workbook(content, mutator):
        wb = load_workbook(BytesIO(content))
        mutator(wb.active)
        out = BytesIO()
        wb.save(out)
        return out.getvalue()

    headers = {
        "Authorization": "Bearer " + create_test_session("test-password", "operator"),
        "X-Production-Area": "cubuk-filtre",
    }

    # Toggle M-01 Aktif -> Pasif -> 200
    valid_bytes = edit_workbook(
        sheet_bytes,
        lambda ws: [setattr(row[4], "value", "Pasif") for row in ws.iter_rows(min_row=2) if row[1].value == "milling" and row[2].value == "M-01"],
    )
    ok = cubuk_filtre_workspace.post(
        "/api/parameter-sheet/import",
        headers=headers,
        files={"file": ("filter-edit.xlsx", valid_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert ok.status_code == 200, ok.text
    assert any(c["process"] == "milling" and c["resource"] == "M-01" and c["after"][1] == "Pasif" for c in ok.json()["changes"])

    # Mark ALL diameter-grinding resources (CG-01 & CG-02) Pasif -> 422
    zero_active_bytes = edit_workbook(
        sheet_bytes,
        lambda ws: [setattr(row[4], "value", "Pasif") for row in ws.iter_rows(min_row=2) if row[1].value == "diameter-grinding"],
    )
    rejected = cubuk_filtre_workspace.post(
        "/api/parameter-sheet/import",
        headers=headers,
        files={"file": ("filter-zero-active.xlsx", zero_active_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert rejected.status_code == 422, rejected.text
    assert "en az bir aktif kaynak" in rejected.text


@pytest.mark.parametrize("method", ["put", "patch"])
@pytest.mark.parametrize("target", ["turning", "diameter-grinding"])
def test_be_ap06_cubuk_filtre_zero_active_transition_rejected_via_planning_state(cubuk_filtre_workspace, method, target):
    original = db.planning_state()
    seed = copy.deepcopy(original["seed"])
    if target == "turning":
        product = seed["products"][0]
        product["inactiveMachineIds"] = list(product["eligibleMachines"])
    else:
        entry = next(p for p in seed["processMasterData"]["products"][0]["processes"] if p["process"] == target)
        entry["inactiveResourceIds"] = list(entry["resourcePriority"])

    response = write_filter(cubuk_filtre_workspace, seed, role="operator", method=method, transaction_id=f"be-ap06-{target}-{method}")
    assert response.status_code == 403, response.text
    assert "en az bir aktif kaynak" in response.text
    assert db.planning_state() == original


@pytest.mark.parametrize("target", ["turning", "diameter-grinding"])
def test_be_ap07_admin_cubuk_filtre_zero_active_transition_rejected(cubuk_filtre_workspace, target):
    original = db.planning_state()
    seed = copy.deepcopy(original["seed"])
    if target == "turning":
        product = seed["products"][0]
        product["inactiveMachineIds"] = list(product["eligibleMachines"])
    else:
        entry = next(p for p in seed["processMasterData"]["products"][0]["processes"] if p["process"] == target)
        entry["inactiveResourceIds"] = list(entry["resourcePriority"])

    response = write_filter(cubuk_filtre_workspace, seed, role="admin", method="put", transaction_id=f"be-ap07-admin-{target}")
    assert response.status_code == 422, response.text
    assert "en az bir aktif kaynak" in response.text
    assert db.planning_state() == original


def test_be_ap08_operator_cannot_edit_cubuk_filtre_downstream_rate_via_api(cubuk_filtre_workspace):
    original = db.planning_state()
    seed = copy.deepcopy(original["seed"])
    entry = next(p for p in seed["processMasterData"]["products"][0]["processes"] if p["process"] == "diameter-grinding")
    first_rid = entry["resourcePriority"][0]
    entry["unitsPerShift"][first_rid] = entry["unitsPerShift"][first_rid] + 50
    response = write_filter(cubuk_filtre_workspace, seed, role="operator", method="put", transaction_id="be-ap08-rate")
    assert response.status_code == 403, response.text
    assert db.planning_state() == original


def test_planner_can_pause_and_resume_type_without_changing_production(workspace):
    original = db.planning_state()["seed"]
    paused = copy.deepcopy(original)
    paused["products"][0]["planningInactive"] = True
    denied = write(workspace, paused, role="viewer", transaction_id="type-viewer")
    assert denied.status_code == 403, denied.text
    response = write(workspace, paused, transaction_id="type-pause")
    assert response.status_code == 200, response.text

    imported = copy.deepcopy(db.planning_state()["seed"])
    assert imported["products"][0]["planningInactive"] is True
    del imported["products"][0]["planningInactive"]
    imported["orders"][0]["quantity"] += 42
    response = write(workspace, imported, method="put")
    assert response.status_code == 200, response.text
    db.init_database()
    restored = db.planning_state()["seed"]
    assert restored["products"][0]["planningInactive"] is True
    assert restored["orders"][0]["quantity"] == imported["orders"][0]["quantity"]
    for field in ("manualBatches", "productionHistory", "wipLots", "processCurrentJobs"):
        assert restored.get(field) == original.get(field)

    restored["products"][0]["planningInactive"] = False
    response = write(workspace, restored, transaction_id="type-resume")
    assert response.status_code == 200, response.text
    assert db.planning_state()["seed"]["products"][0]["planningInactive"] is False
