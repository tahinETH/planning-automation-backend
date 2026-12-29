import hashlib
import json
import subprocess
from datetime import datetime
from io import BytesIO
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app import delivery_reports as reports
from app import main, node_runtime


@pytest.fixture
def saved(monkeypatch):
    today = datetime.now(ZoneInfo("Europe/Istanbul")).date().isoformat()
    seed = {"orders": [], "products": [], "preferences": [], "machines": [], "manualBatches": [],
            "productionHistory": [{"id": "shipment", "product": "PART-A", "inventoryStatus": "delivered", "completedQuantity": 80, "deliveredAt": today}]}
    state = {"seed": seed, "updatedAt": "2026-09-16T10:00:00Z"}
    monkeypatch.setattr(reports, "planning_state", lambda: state)
    monkeypatch.setattr(main, "planning_state", lambda: state)
    return state, {"startDate": today, "endDate": today}


@pytest.fixture
def client():
    with TestClient(main.app) as client:
        token = client.post("/api/auth/login", json={"password": "test-password"}).json()["token"]
        client.headers["Authorization"] = f"Bearer {token}"
        yield client


def test_shared_runtime_preview_and_workbook_are_from_saved_state(saved, client):
    state, scope = saved
    request = {"expectedRevision": state["updatedAt"], **scope}
    response = client.post("/api/delivery-plan/preview", json=request)
    assert response.status_code == 200, response.text
    snapshot = response.json()
    assert snapshot["report"]["total"] == 80
    assert snapshot["report"]["remaining"] == 0
    assert snapshot["report"]["complete"] is True
    response = client.post("/api/delivery-plan/export", json={**request, "digest": snapshot["digest"], "calculationDate": snapshot["calculationDate"]})
    assert response.status_code == 200, response.text
    workbook = load_workbook(BytesIO(response.content))
    sheet = workbook["Teslimat Planı"]
    assert sheet["B7"].value == "PART-A"
    assert sum(sheet.cell(7, col).value for col in range(12, sheet.max_column + 1) if type(sheet.cell(7, col).value) is int) == 80
    assert workbook["Rapor doğrulaması"]["B1"].value == state["updatedAt"]
    assert workbook["Rapor doğrulaması"]["B5"].value == snapshot["digest"]


def test_old_client_totals_and_extra_input_cannot_bypass_authority(saved, client):
    state, scope = saved
    assert client.post("/api/delivery-plan/export", json={**scope, "weeks": [], "rows": []}).status_code == 422
    assert client.post("/api/delivery-plan/preview", json={"expectedRevision": state["updatedAt"], **scope, "seed": {}}).status_code == 422
    assert client.post("/api/delivery-plan/preview", json={"expectedRevision": state["updatedAt"], **scope, "startDate": "2026-02-30"}).status_code == 422


def test_revision_and_digest_conflicts_require_new_preview(saved, client):
    state, scope = saved
    request = {"expectedRevision": state["updatedAt"], **scope}
    snapshot = client.post("/api/delivery-plan/preview", json=request).json()
    export = {**request, "digest": snapshot["digest"], "calculationDate": snapshot["calculationDate"]}
    assert client.post("/api/delivery-plan/export", json={**export, "digest": "0" * 64}).status_code == 409
    assert client.post("/api/delivery-plan/export", json={**export, "calculationDate": "2000-01-01"}).status_code == 409
    state["updatedAt"] = "2026-09-16T11:00:00Z"
    assert client.post("/api/delivery-plan/export", json=export).status_code == 409


def test_change_during_runtime_is_rejected(saved, monkeypatch):
    state, scope = saved
    calculate = reports.run_delivery_runtime
    def racing(*args):
        result = calculate(*args)
        state["updatedAt"] = "new"
        return result
    monkeypatch.setattr(reports, "run_delivery_runtime", racing)
    with pytest.raises(reports.DeliveryReportError, match="sırasında"):
        reports.report_snapshot(state["updatedAt"], scope)


def test_undated_material_is_visible_but_cannot_be_certified(saved, client):
    state, scope = saved
    # A positive held lot with no route must be inventoried, never promised on a guessed date.
    state["seed"]["wipLots"] = [{"id": "held", "product": "PART-B", "availableQuantity": 120, "stage": "on-hold", "completedSteps": []}]
    request = {"expectedRevision": state["updatedAt"], **scope}
    response = client.post("/api/delivery-plan/preview", json=request)
    assert response.status_code == 200, response.text
    snapshot = response.json()
    assert snapshot["report"]["undatedQuantity"] == 120
    assert snapshot["report"]["total"] == 80
    assert snapshot["report"]["complete"] is False
    response = client.post("/api/delivery-plan/export", json={**request, "digest": snapshot["digest"], "calculationDate": snapshot["calculationDate"]})
    assert response.status_code == 422


def test_runtime_timeout_is_bounded_and_does_not_fallback(saved, monkeypatch):
    state, scope = saved
    def timeout(*args, **kwargs):
        assert kwargs["timeout"] == 20
        assert "NODE_OPTIONS" not in kwargs["env"]
        assert "shell" not in kwargs
        raise subprocess.TimeoutExpired(args[0], kwargs["timeout"])
    monkeypatch.setattr(node_runtime.subprocess, "run", timeout)
    with pytest.raises(reports.DeliveryReportError) as error:
        reports.report_snapshot(state["updatedAt"], scope)
    assert error.value.status == 503


def test_runtime_output_schema_and_bundle_integrity_fail_closed(saved, monkeypatch, tmp_path):
    state, scope = saved
    def malformed(*args, **kwargs):
        kwargs["stdout"].write(b'{"error":"", "complete":true}')
    monkeypatch.setattr(node_runtime.subprocess, "run", malformed)
    with pytest.raises(reports.DeliveryReportError):
        reports.report_snapshot(state["updatedAt"], scope)
    runtime = tmp_path / "delivery-runtime.cjs"
    runtime.write_text("invalid")
    runtime.with_suffix(".cjs.json").write_text(json.dumps({"runtimeSha256": hashlib.sha256(b"different").hexdigest()}))
    monkeypatch.setattr(reports, "RUNTIME", runtime)
    with pytest.raises(reports.DeliveryReportError) as error:
        reports.report_snapshot(state["updatedAt"], scope)
    assert error.value.status == 503


def test_export_scope_change_requires_fresh_preview_and_download_preserves_state(saved, client):
    """DEL-EXP01: changed dates cannot reuse a verified file; export is read-only."""
    import copy
    from datetime import date, timedelta
    state, scope = saved
    before = copy.deepcopy(state)
    request = {"expectedRevision": state["updatedAt"], **scope}
    snapshot = client.post("/api/delivery-plan/preview", json=request).json()
    changed = {**request, "endDate": (date.fromisoformat(scope["endDate"]) + timedelta(days=7)).isoformat()}
    stale = client.post("/api/delivery-plan/export", json={**changed, "digest": snapshot["digest"], "calculationDate": snapshot["calculationDate"]})
    assert stale.status_code == 409
    fresh = client.post("/api/delivery-plan/preview", json=changed).json()
    exported = client.post("/api/delivery-plan/export", json={**changed, "digest": fresh["digest"], "calculationDate": fresh["calculationDate"]})
    assert exported.status_code == 200, exported.text
    assert exported.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert f'Teslimat_Plani_{changed["startDate"]}_{changed["endDate"]}.xlsx' in exported.headers["content-disposition"]
    assert exported.content.startswith(b"PK")
    workbook = load_workbook(BytesIO(exported.content))
    assert workbook["Rapor doğrulaması"]["B5"].value == fresh["digest"]
    assert workbook.calculation.fullCalcOnLoad is True
    assert state == before


@pytest.mark.parametrize("area", ["torna", "cubuk-filtre"])
@pytest.mark.parametrize("endpoint", ["preview", "export"])
def test_retired_cnc_method_has_no_api(saved, client, monkeypatch, area, endpoint):
    state, scope = saved
    before = json.dumps(state, sort_keys=True)
    monkeypatch.setattr(main, "report_snapshot", lambda *a, **kw: pytest.fail("Retired endpoint reached runtime"))
    response = client.post(f"/api/delivery-plan/cnc-plus-three/{endpoint}", headers={"X-Production-Area": area},
                           json={"expectedRevision": state["updatedAt"], **scope})
    assert response.status_code == 404
    assert json.dumps(state, sort_keys=True) == before


def test_missed_start_uses_server_evidence_and_invalidates_preview(saved, client, monkeypatch):
    from datetime import date, timedelta

    state, scope = saved
    today = date.fromisoformat(scope["startDate"])
    serial = (today - date(1899, 12, 30)).days
    state["seed"]["manualBatches"] = [{"id": "waiting", "workOrder": "WO-A", "sequence": 1, "product": "PART-A",
        "machineId": "C-14", "quantity": 1920, "orderQuantity": 1920, "start": serial - 1, "end": serial + 1,
        "status": "planned", "locked": True, "diameter": "20", "batchSize": 1920, "dailyRate": 960,
        "availableStart": serial - 1, "planEnd": serial + 7, "setupHours": 0, "runHours": 48}]
    before = json.dumps(state, sort_keys=True)
    order = {"uretimNo": "WO-A", "product": "PART-A", "currentStage": "turning-in-progress", "turningProducedQty": 0}
    snapshot = {"area": "torna", "capturedAt": today.isoformat()+"T09:00:00+03:00", "workOrders": [order]}
    monkeypatch.setattr(reports, "is_environment_allowed", lambda config: True)
    monkeypatch.setattr(reports, "get_latest_snapshot", lambda config, area: {"snapshot": snapshot})
    req = {"expectedRevision": state["updatedAt"], **scope, "endDate": (today + timedelta(days=12)).isoformat()}
    path = "/api/delivery-plan/"
    first = client.post(path+"preview", json=req).json()
    assert first["report"]["remaining"] == 1920
    order["currentStage"] = "not-started"
    def export(preview):
        return client.post(path+"export", json={**req, "digest": preview["digest"], "calculationDate": preview["calculationDate"]})
    assert export(first).status_code == 409
    pending = client.post(path+"preview", json=req).json()
    assert pending["report"]["remaining"] == 0
    assert pending["report"]["delivered"] == 80
    assert pending["report"]["undatedQuantity"] == 1920
    assert pending["report"]["undated"][0]["reasons"][0]["code"] == "cpm-turning-not-started"
    assert export(pending).status_code == 422
    assert client.post(path+"preview", json={**req,"turningSnapshot":None}).status_code == 422
    order["currentStage"] = "turning-in-progress"
    assert export(pending).status_code == 409
    ready = client.post(path+"preview", json=req).json()
    assert ready["report"]["remaining"] == 1920
    assert export(ready).status_code == 200
    assert json.dumps(state, sort_keys=True) == before


def test_personal_draft_delivery_preview_and_export_use_composed_draft_and_enforce_revisions(saved, client):
    from datetime import date, timedelta
    from app import collaboration
    from app.auth import CurrentUser

    state, scope = saved
    today = date.fromisoformat(scope["startDate"])
    serial = (today - date(1899, 12, 30)).days
    state["seed"].update(schemaVersion=22, holidays=[], calendarEvents=[], restrictions=[], savedBatches=[])
    state["seed"]["products"] = [{"product": "R902745116", "diameter": "20", "batchSize": 100, "generalMachine": "C-01", "eligibleMachines": ["C-01"], "dailyRate": 300}]
    # A real route now requires a turning resource as well as the product code.
    state["seed"]["machines"] = [{"id": "C-01", "name": "C-01", "active": True, "shiftFactor": 3, "finishOffset": 0,
                                  "availableStart": serial, "planEnd": serial + 30, "rates": {"R902745116": 100},
                                  "note": "", "capacityFactor": 1, "currentJob": {"diameter": "", "workOrder": "", "quantity": 0, "remainingQuantity": 0, "product": "", "start": 0, "end": 0}}]
    draft_seed = json.loads(json.dumps(state["seed"]))
    draft_seed["manualBatches"] = [{
        "id": "draft-only-batch", "sequence": 1, "product": "R902745116", "machineId": "C-01", "quantity": 100,
        "orderQuantity": 100, "start": serial, "end": serial + 0.5, "status": "planned", "diameter": "20",
        "batchSize": 100, "dailyRate": 100, "availableStart": serial - 4, "planEnd": serial + 7, "setupHours": 0, "runHours": 12,
    }]
    owner = CurrentUser(id="test-admin", name="Test Yöneticisi", email="admin@example.com", role="admin")
    scenario = collaboration.save_scenario({
        "id": "draft-delivery-test", "name": "Kişisel Teslimat Taslağı", "notes": "",
        "worldRevision": state["updatedAt"], "seed": draft_seed, "result": {"state": "planned", "batches": draft_seed["manualBatches"], "summary": {}},
    }, owner)
    wide_scope = {"startDate": scope["startDate"], "endDate": (today + timedelta(days=7)).isoformat()}
    req = {
        "expectedRevision": state["updatedAt"],
        "scenarioId": scenario["id"],
        "scenarioRevision": scenario["revision"],
        **wide_scope,
    }
    preview = client.post("/api/delivery-plan/preview", json=req)
    assert preview.status_code == 200, preview.text
    snap = preview.json()
    assert snap["scenarioId"] == scenario["id"]
    assert snap["scenarioRevision"] == scenario["revision"]
    assert snap["report"]["remaining"] == 100, (snap["report"]["undated"],snap["report"]["events"])
    assert snap["report"]["total"] == 180

    # Shared world (without draft batch) has 0 remaining, proving draft was composed
    shared_preview = client.post("/api/delivery-plan/preview", json={"expectedRevision": state["updatedAt"], **wide_scope})
    assert shared_preview.status_code == 200
    assert shared_preview.json()["report"]["remaining"] == 0

    exported = client.post("/api/delivery-plan/export", json={**req, "digest": snap["digest"], "calculationDate": snap["calculationDate"]})
    assert exported.status_code == 200, exported.text
    assert "Teslimat_Plani_Taslak_" in exported.headers["Content-Disposition"]
    workbook = load_workbook(BytesIO(exported.content))
    assert "Kişisel taslak" in workbook["Rapor doğrulaması"]["B6"].value

    # Stale scenario revision returns 409; partial pair returns 422
    assert client.post("/api/delivery-plan/preview", json={**req, "scenarioRevision": scenario["revision"] + 1}).status_code == 409
    assert client.post("/api/delivery-plan/preview", json={"expectedRevision": state["updatedAt"], "scenarioId": scenario["id"], **wide_scope}).status_code == 422


def test_daily_delivery_plan_preview_and_export(saved, client):
    from datetime import timedelta

    state, _scope = saved
    today = datetime.now(ZoneInfo("Europe/Istanbul")).date()
    start = (today - timedelta(days=2)).isoformat()
    end = (today + timedelta(days=5)).isoformat()

    weekly_req = {"expectedRevision": state["updatedAt"], "startDate": start, "endDate": end, "granularity": "weekly"}
    daily_req = {"expectedRevision": state["updatedAt"], "startDate": start, "endDate": end, "granularity": "daily"}
    weekly_snap = client.post("/api/delivery-plan/preview", json=weekly_req)
    daily_snap = client.post("/api/delivery-plan/preview", json=daily_req)
    assert weekly_snap.status_code == 200, weekly_snap.text
    assert daily_snap.status_code == 200, daily_snap.text
    w = weekly_snap.json()
    d = daily_snap.json()
    assert w["digest"] != d["digest"]
    assert d["report"]["total"] == w["report"]["total"] == 80
    assert any("Devreden" in col["label"] for col in d["report"]["payload"]["weeks"])
    assert any(col["kind"] == "plan" and "KW" not in col["label"] for col in d["report"]["payload"]["weeks"])

    # Weekly digest cannot export daily report
    mismatch = client.post("/api/delivery-plan/export", json={**daily_req, "digest": w["digest"], "calculationDate": w["calculationDate"]})
    assert mismatch.status_code == 409

    exported = client.post("/api/delivery-plan/export", json={**daily_req, "digest": d["digest"], "calculationDate": d["calculationDate"]})
    assert exported.status_code == 200, exported.text
    assert "Teslimat_Plani_Gunluk_" in exported.headers["Content-Disposition"]
    workbook = load_workbook(BytesIO(exported.content))
    assert "Günlük görünüm" in workbook["Rapor doğrulaması"]["B6"].value


def test_shipment_evidence_without_turning_queue_includes_conflicting_owners(monkeypatch):
    order = {"uretimNo": "W1", "product": "P", "orderStatus": 10, "warehouse145hStatus": "read",
             "warehouse145hDocuments": [{"lineId": "L1", "quantity": 949}],
             "stages": [{"workCenterCode": "010", "goodQty": 1000, "scrapQty": 0, "machineOutputs": ["secret"]},
                        {"workCenterCode": "290", "goodQty": 951, "machineOutputs": ["private"]},
                        {"workCenterCode": "040", "goodQty": 981, "scrapQty": 2, "totalProducedQty": 983,
                         "lastRunAt": "2026-12-16T10:00:00+03:00", "machineOutputs": ["private"]}]}
    snapshot = {"area": "torna", "capturedAt": "2026-12-16T12:00:00+03:00",
                "workOrders": [order, {**order, "uretimNo": "W2"}, {"uretimNo": "W3"}]}
    monkeypatch.setattr(reports, "is_environment_allowed", lambda config: True)
    monkeypatch.setattr(reports, "get_latest_snapshot", lambda config, area: {"snapshot": snapshot})
    seed = {"wipLots": [{"stage": "on-hold", "workOrder": "W1"}]}
    rows = reports._turning_snapshot(seed)["workOrders"]
    assert [r["uretimNo"] for r in rows] == ["W1", "W2"]
    assert rows[0]["orderStatus"] == 10
    assert rows[0]["stages"] == [
        {"workCenterCode": "290", "goodQty": 951},
        {"workCenterCode": "040", "goodQty": 981, "scrapQty": 2, "totalProducedQty": 983,
         "lastRunAt": "2026-12-16T10:00:00+03:00"},
    ]
    assert rows[0]["warehouse145hDocuments"] == order["warehouse145hDocuments"]
    assert reports._turning_snapshot({**seed, "productionArea": "cubuk-filtre"}) is None


def test_run_delivery_runtime_closes_drilling_cpm_balance_hold(monkeypatch):
    tz = ZoneInfo("Europe/Istanbul")
    now = datetime.now(tz)
    today = now.date().isoformat()
    yesterday_serial = (datetime.combine(now.date(), datetime.min.time(), tzinfo=ZoneInfo("UTC")).timestamp() - 86400 - datetime(1899, 12, 30, tzinfo=ZoneInfo("UTC")).timestamp()) / 86400
    today_serial = yesterday_serial + 1
    held_lot = {
        "id": "held-040",
        "sourceHistoryEntryId": "hist-040",
        "product": "PART-HOLD",
        "workOrder": "320-HOLD-040",
        "family": "piston",
        "originalQuantity": 1,
        "availableQuantity": 1,
        "deliveredQuantity": 0,
        "scrappedQuantity": 0,
        "readyAt": yesterday_serial,
        "stage": "on-hold",
        "cpmBalanceReview": True,
        "heldFromStage": "drilling-queue",
        "heldNextProcess": "drilling",
        "completedSteps": [{"process": "turning", "resourceId": "C-01", "resourceName": "Torna 1",
                            "start": yesterday_serial - 1, "end": yesterday_serial, "quantity": 1995,
                            "recordedAt": "2026-12-15T10:00:00Z"}],
        "createdAt": "2026-12-15T10:00:00Z",
        "updatedAt": "2026-12-16T10:00:00Z",
    }
    child_lot = {
        "id": "child-040",
        "sourceHistoryEntryId": "hist-040",
        "parentLotId": "held-040",
        "product": "PART-HOLD",
        "workOrder": "320-HOLD-040",
        "family": "piston",
        "originalQuantity": 1993,
        "availableQuantity": 1993,
        "deliveredQuantity": 0,
        "scrappedQuantity": 0,
        "readyAt": today_serial,
        "stage": "delivery-ready",
        "completedSteps": [
            held_lot["completedSteps"][0],
            {"process": "drilling", "resourceId": "D-01", "resourceName": "Delme 1",
             "start": yesterday_serial, "end": today_serial, "quantity": 1993,
             "recordedAt": "2026-12-16T10:00:00Z"},
        ],
        "createdAt": "2026-12-16T10:00:00Z",
        "updatedAt": "2026-12-16T10:00:00Z",
    }
    seed = {
        "productionArea": "torna",
        "orders": [],
        "products": [],
        "preferences": [],
        "machines": [],
        "manualBatches": [],
        "productionHistory": [{
            "id": "hist-040", "machineId": "C-01", "machineName": "Torna 1",
            "workOrder": "320-HOLD-040", "product": "PART-HOLD",
            "originalQuantity": 1995, "completedQuantity": 1994,
            "start": yesterday_serial - 1, "plannedEnd": yesterday_serial, "completedAt": yesterday_serial,
            "archivedAt": "2026-12-15T10:00:00Z", "process": "turning",
            "inventoryStatus": "semi-finished", "statusChangedAt": "2026-12-16T10:00:00Z",
        }],
        "wipLots": [held_lot, child_lot],
    }
    snapshot = {
        "area": "torna",
        "capturedAt": now.isoformat(),
        "workOrders": [{
            "uretimNo": "320-HOLD-040",
            "product": "PART-HOLD",
            "orderStatus": 10,
            "currentStage": "deburring-queue",
            "stages": [{"workCenterCode": "040", "goodQty": 1993, "scrapQty": 1,
                        "totalProducedQty": 1994, "lastRunAt": "2026-12-16T09:00:00+03:00",
                        "machineOutputs": ["omitted"]}],
        }],
    }
    monkeypatch.setattr(reports, "is_environment_allowed", lambda config: True)
    monkeypatch.setattr(reports, "get_latest_snapshot", lambda config, area: {"snapshot": snapshot})
    report, _ = reports.run_delivery_runtime(seed, {"startDate": today, "endDate": today}, today)
    assert report["complete"] is True
    assert report["undatedQuantity"] == 0
    assert report["total"] == 1993


@pytest.mark.parametrize("period", ["daily", "weekly"])
def test_manual_dates_require_exact_jobs_and_match_verified_workbook(saved, client, period):
    from copy import deepcopy
    from datetime import date, timedelta

    state, scope = saved
    today = scope["startDate"]
    after = (date.fromisoformat(today) + timedelta(days=1)).isoformat()
    state["seed"]["wipLots"] = [
        {"id": key, "product": "PART-B", "workOrder": "=1012", "availableQuantity": qty,
         "stage": "on-hold", "completedSteps": []} for key, qty in [("first", 37), ("second", 13)]
    ]
    original = deepcopy(state)
    request = {"expectedRevision": state["updatedAt"], **scope, "granularity": period}
    def preview(dates):
        return client.post("/api/delivery-plan/preview", json={**request, "manualDates": dates})
    first = {"id": "first", "date": today}
    second = {"id": "second", "date": today}
    assert preview([]).json()["report"]["undatedQuantity"] == 50
    for invalid in [[first], [first, first], [first, {**second, "date": "2026-02-30"}],
                    [first, {**second, "id": "other"}], [first, {**second, "quantity": 100}]]:
        assert preview(invalid).status_code == 422
    dates = [first, second]
    checked = preview(dates)
    assert checked.status_code == 200, checked.text
    snap = checked.json()
    report = snap["report"]
    assert report["complete"] and report["undated"] == [] and report["remaining"] == 50
    assert report["total"] == 130 and report["delivered"] == 80
    assert not report["events"]
    export = {**request, "digest": snap["digest"], "calculationDate": today, "manualDates": dates}
    changed = {**export, "manualDates": [first, {**second, "date": after}]}
    assert client.post("/api/delivery-plan/export", json=changed).status_code == 409
    response = client.post("/api/delivery-plan/export", json=export)
    assert response.status_code == 200, response.text[:120] if response.status_code != 200 else ""
    book = load_workbook(BytesIO(response.content))
    assert "manuel" in book["Teslimat Planı"]["D1"].value
    manual = book["Manuel tarihler"]
    assert manual["A2"].data_type == "s" and manual["A2"].value == "=1012"
    assert manual["C2"].value + manual["C3"].value == 50
    assert manual["D2"].value.date().isoformat() == today
    assert "Manuel" in book["Rapor doğrulaması"]["B6"].value
    assert state == original
    assert preview([]).json()["report"]["undatedQuantity"] == 50


@pytest.mark.parametrize("period", ["daily", "weekly"])
def test_exclude_only_held_portion_and_reverify_other_dates(saved, client, period):
    from copy import deepcopy

    state, scope = saved
    today = scope["startDate"]
    state["seed"]["wipLots"] = [
        {"id": key, "product": "PART-A", "workOrder": "=806", "availableQuantity": qty,
         "stage": stage, "completedSteps": []}
        for key, stage, qty in [("held", "on-hold", 953), ("other", "unclassified", 13)]
    ]
    original = deepcopy(state)
    request = {"expectedRevision": state["updatedAt"], **scope, "granularity": period, "excludeHeld": True}
    preview, export = "/api/delivery-plan/preview", "/api/delivery-plan/export"
    assert client.post(preview, json={**request, "excludeHeld": "true"}).status_code == 422
    snap = client.post(preview, json=request).json()
    assert snap["report"]["undatedQuantity"] == 13
    assert [row["id"] for row in snap["report"]["excludedHeld"]] == ["held"]
    assert not snap["report"]["complete"]
    assert client.post(export, json={**request, "calculationDate": today, "digest": snap["digest"]}).status_code == 422
    dates = [{"id": "other", "date": today}]
    assert client.post(preview, json={**request, "manualDates": dates + [{"id": "held", "date": today}]}).status_code == 422
    request["manualDates"] = dates
    verified = client.post(preview, json=request).json()
    report = verified["report"]
    assert report["complete"] and report["total"] == 93 and report["delivered"] == 80
    assert report["remaining"] == 13
    payload = report["payload"]
    assert [q for w, q in zip(payload["weeks"], payload["rows"][0]["weeklyQuantities"]) if w["kind"] == "carryover"] == [13]
    response = client.post(export, json={**request, "calculationDate": today, "digest": verified["digest"]})
    assert response.status_code == 200
    book = load_workbook(BytesIO(response.content))
    assert "953" in book["Teslimat Planı"]["D1"].value
    assert book["Manuel tarihler"]["C2"].value == 13
    held = book["Plan dışı işler"]
    assert held.max_row == 2 and held["C2"].value == 953
    assert held["A2"].value == "=806" and held["A2"].data_type == "s"
    assert held["D2"].value == "Blokeli" and held["F2"].value
    assert state == original


def test_only_holds_can_be_excluded_without_dates_but_cannot_reuse_preview(saved, client):
    state, scope = saved
    state["seed"]["wipLots"] = [{"id": "held", "product": "PART-B", "availableQuantity": 908,
                                 "stage": "on-hold", "completedSteps": []}]
    request = {"expectedRevision": state["updatedAt"], **scope, "excludeHeld": True}
    snap = client.post("/api/delivery-plan/preview", json=request).json()
    assert snap["report"]["complete"] and snap["report"]["undatedQuantity"] == 0
    assert snap["report"]["total"] == 80 and snap["report"]["remaining"] == 0
    export = {**request, "digest": snap["digest"], "calculationDate": snap["calculationDate"]}
    assert client.post("/api/delivery-plan/export", json={**export, "excludeHeld": False}).status_code == 409
    book = load_workbook(BytesIO(client.post("/api/delivery-plan/export", json=export).content))
    assert "Manuel tarihler" not in book.sheetnames and book["Plan dışı işler"]["C2"].value == 908


def test_unposted_145h_shipment_evidence_counts_once_for_shared_and_personal_draft(saved, client):
    from datetime import date, timedelta
    from app import collaboration
    from app.auth import CurrentUser

    state, scope = saved
    today = date.fromisoformat(scope["startDate"])
    serial = (today - date(1899, 12, 30)).days
    snapshot_day = (today - timedelta(days=2)).isoformat()
    delivery_day = today.isoformat()
    state["seed"].update(schemaVersion=22, holidays=[], calendarEvents=[], restrictions=[], savedBatches=[])
    state["seed"]["orders"] = []
    state["seed"]["orderImportGrossOrders"] = []
    state["seed"]["products"] = [{"product": "R902745116", "diameter": "20", "batchSize": 100, "generalMachine": "C-01", "eligibleMachines": ["C-01"], "dailyRate": 300}]
    state["seed"]["machines"] = [{"id": "C-01", "name": "C-01", "active": True, "shiftFactor": 3, "finishOffset": 0,
                                  "availableStart": serial, "planEnd": serial + 30, "rates": {"R902745116": 100},
                                  "note": "", "capacityFactor": 1, "currentJob": {"diameter": "", "workOrder": "", "quantity": 0, "remainingQuantity": 0, "product": "", "start": 0, "end": 0}}]
    state["seed"]["customerDemand"] = {
        "sourceFile": "Selsa_test.xlsx",
        "snapshotDate": snapshot_day,
        "importedAt": f"{snapshot_day}T08:00:00Z",
        "activeScope": {"startWeekId": "W1", "endWeekId": "W1"},
        "weeks": [{"id": "W1", "weekStart": (today - timedelta(days=today.weekday())).isoformat(),
                   "weekEnd": (today + timedelta(days=5 - today.weekday())).isoformat()}],
        "products": [{"product": "R902745116", "family": "PISTON", "weeklyDemands": [{"weekId": "W1", "balance": -200, "cumulativeQuantity": 200}]}],
    }
    state["seed"]["productionHistory"] = [
        {"id": "h-posted", "workOrder": "320-1", "product": "R902745116", "originalQuantity": 80, "completedQuantity": 80,
         "inventoryStatus": "delivered", "deliveredAt": delivery_day, "deliveredAtPrecision": "day", "process": "turning",
         "machineId": "C-01", "machineName": "C-01", "start": serial - 2, "plannedEnd": serial - 1, "completedAt": serial - 1,
         "archivedAt": f"{delivery_day}T08:00:00Z", "statusChangedAt": f"{delivery_day}T08:00:00Z",
         "cpm145hLineId": "L1", "cpm145hDocumentAt": delivery_day},
        {"id": "h-open", "workOrder": "320-2", "product": "R902745116", "originalQuantity": 100, "completedQuantity": 100,
         "inventoryStatus": "semi-finished", "process": "turning", "machineId": "C-01", "machineName": "C-01",
         "start": serial - 2, "plannedEnd": serial - 1, "completedAt": serial - 1,
         "archivedAt": f"{snapshot_day}T08:00:00Z", "statusChangedAt": f"{snapshot_day}T08:00:00Z"},
    ]
    state["seed"]["wipLots"] = [
        {"id": "lot-open", "sourceHistoryEntryId": "h-open", "workOrder": "320-2", "product": "R902745116", "family": "piston",
         "stage": "delivery-ready", "originalQuantity": 100, "availableQuantity": 100, "deliveredQuantity": 0,
         "scrappedQuantity": 0, "readyAt": serial,
         "completedSteps": [
             {"process": "turning", "resourceId": "C-01", "resourceName": "C-01", "start": serial - 3, "end": serial - 2, "quantity": 100, "recordedAt": f"{snapshot_day}T08:00:00Z"},
             {"process": "drilling", "resourceId": "D-01", "resourceName": "D-01", "start": serial - 2, "end": serial - 1.5, "quantity": 100, "recordedAt": f"{snapshot_day}T08:00:00Z"},
             {"process": "deburring", "resourceId": "B-01-S1", "resourceName": "B-01-S1", "start": serial - 1.5, "end": serial - 1, "quantity": 100, "recordedAt": f"{snapshot_day}T08:00:00Z"},
             {"process": "gkm", "resourceId": "V-01", "resourceName": "V-01", "start": serial - 1, "end": serial - 0.5, "quantity": 100, "recordedAt": f"{snapshot_day}T08:00:00Z"},
         ],
         "createdAt": f"{snapshot_day}T08:00:00Z", "updatedAt": f"{snapshot_day}T08:00:00Z"},
    ]
    state["seed"]["shipmentEvidence"] = [
        {"workOrder": "320-1", "product": "R902745116", "lines": [
            {"lineId": "L1", "trace": "320-1", "product": "R902745116", "source": "196", "destination": "145H",
             "cancellationCode": "0", "documentAt": delivery_day, "quantity": 80},
        ]},
        {"workOrder": "320-2", "product": "R902745116", "lines": [
            {"lineId": "L2", "trace": "320-2", "product": "R902745116", "source": "196", "destination": "145H",
             "cancellationCode": "0", "documentAt": delivery_day, "quantity": 90},
        ]},
    ]
    wide_scope = {"startDate": snapshot_day, "endDate": delivery_day}
    shared_req = {"expectedRevision": state["updatedAt"], **wide_scope}
    shared_preview = client.post("/api/delivery-plan/preview", json=shared_req)
    assert shared_preview.status_code == 200, shared_preview.text
    snap = shared_preview.json()
    report = snap["report"]
    assert report["delivered"] == 170
    assert report["remaining"] == 10
    assert report["difference"] == -20
    payload = report["payload"]
    carryover = [q for w, q in zip(payload["weeks"], payload["rows"][0]["weeklyQuantities"]) if w["kind"] == "carryover"]
    after_order = sum(q for w, q in zip(payload["weeks"], payload["rows"][0]["weeklyQuantities"]) if w["kind"] == "actual-after-order")
    assert carryover == [10]
    assert after_order == 170
    exported = client.post("/api/delivery-plan/export", json={**shared_req, "digest": snap["digest"], "calculationDate": snap["calculationDate"]})
    assert exported.status_code == 200, exported.text

    owner = CurrentUser(id="test-admin", name="Test Yöneticisi", email="admin@example.com", role="admin")
    draft_seed = json.loads(json.dumps(state["seed"]))
    draft_seed.pop("shipmentEvidence", None)
    scenario = collaboration.save_scenario({
        "id": "draft-145h-test", "name": "145H Taslak", "notes": "",
        "worldRevision": state["updatedAt"], "seed": draft_seed, "result": {"state": "planned", "batches": [], "summary": {}},
    }, owner)
    draft_req = {"expectedRevision": state["updatedAt"], "scenarioId": scenario["id"], "scenarioRevision": scenario["revision"], **wide_scope}
    draft_preview = client.post("/api/delivery-plan/preview", json=draft_req)
    assert draft_preview.status_code == 200, draft_preview.text
    d_snap = draft_preview.json()
    assert d_snap["report"]["delivered"] == 170
    assert d_snap["report"]["remaining"] == 10, json.dumps(d_snap["report"]["undated"], ensure_ascii=False)
    d_exported = client.post("/api/delivery-plan/export", json={**draft_req, "digest": d_snap["digest"], "calculationDate": d_snap["calculationDate"]})
    assert d_exported.status_code == 200, d_exported.text


def test_live_cpm_145h_snapshot_feeds_delivery_preview_and_export_without_saved_shipment_evidence(saved, client, monkeypatch):
    from datetime import date, timedelta
    from app import collaboration
    from app.auth import CurrentUser

    state, scope = saved
    today = date.fromisoformat(scope["startDate"])
    serial = (today - date(1899, 12, 30)).days
    snapshot_day = (today - timedelta(days=2)).isoformat()
    delivery_day = today.isoformat()
    # Include the next workday when the test runs on Sunday (non-working day for GKM).
    end_day = (today + timedelta(days=1)).isoformat() if today.weekday() == 6 else delivery_day
    w1_start = today - timedelta(days=today.weekday())
    w2_start = w1_start + timedelta(days=7)
    state["seed"].update(schemaVersion=22, holidays=[], calendarEvents=[], restrictions=[], savedBatches=[])
    state["seed"]["orders"] = []
    state["seed"]["orderImportGrossOrders"] = []
    state["seed"]["shipmentEvidence"] = []
    state["seed"]["products"] = [{"product": "R902745116", "diameter": "20", "batchSize": 100, "generalMachine": "C-01", "eligibleMachines": ["C-01"], "dailyRate": 300}]
    state["seed"]["machines"] = [{"id": "C-01", "name": "C-01", "active": True, "shiftFactor": 3, "finishOffset": 0,
                                  "availableStart": serial, "planEnd": serial + 30, "rates": {"R902745116": 100},
                                  "note": "", "capacityFactor": 1, "currentJob": {"diameter": "", "workOrder": "", "quantity": 0, "remainingQuantity": 0, "product": "", "start": 0, "end": 0}}]
    state["seed"]["customerDemand"] = {
        "sourceFile": "Selsa_live.xlsx",
        "snapshotDate": snapshot_day,
        "importedAt": f"{snapshot_day}T08:00:00Z",
        "activeScope": {"startWeekId": "W1", "endWeekId": "W2"},
        "weeks": [
            {"id": "W1", "weekStart": w1_start.isoformat(), "weekEnd": (w1_start + timedelta(days=5)).isoformat()},
            {"id": "W2", "weekStart": w2_start.isoformat(), "weekEnd": (w2_start + timedelta(days=5)).isoformat()},
        ],
        "products": [{"product": "R902745116", "family": "PISTON", "weeklyDemands": [
            {"weekId": "W1", "balance": -1500, "cumulativeQuantity": 1500},
            {"weekId": "W2", "balance": -1500, "cumulativeQuantity": 1500},
        ]}],
    }
    state["seed"]["productionHistory"] = [
        {"id": "h-open-wash", "workOrder": "320-OPEN", "product": "R902745116", "originalQuantity": 520, "completedQuantity": 520,
         "inventoryStatus": "semi-finished", "process": "turning", "machineId": "C-01", "machineName": "C-01",
         "start": serial - 2, "plannedEnd": serial - 1, "completedAt": serial - 1,
         "archivedAt": f"{snapshot_day}T08:00:00Z", "statusChangedAt": f"{snapshot_day}T08:00:00Z"},
        {"id": "h-void-429", "workOrder": "320-2600429", "product": "R902745116", "originalQuantity": 1980, "completedQuantity": 1980,
         "inventoryStatus": "voided", "process": "turning", "machineId": "C-01", "machineName": "C-01",
         "start": serial - 90, "plannedEnd": serial - 89, "completedAt": serial - 89,
         "archivedAt": f"{snapshot_day}T08:00:00Z", "statusChangedAt": f"{snapshot_day}T08:00:00Z"},
    ]
    state["seed"]["wipLots"] = [
        {"id": "lot-open-wash", "sourceHistoryEntryId": "h-open-wash", "workOrder": "320-OPEN", "product": "R902745116", "family": "piston",
         "stage": "washing-buffer", "nextProcess": "gkm", "originalQuantity": 520, "availableQuantity": 520, "deliveredQuantity": 0,
         "scrappedQuantity": 0, "readyAt": serial,
         "completedSteps": [
             {"process": "turning", "resourceId": "C-01", "resourceName": "C-01", "start": serial - 3, "end": serial - 2, "quantity": 520, "recordedAt": f"{snapshot_day}T08:00:00Z"},
             {"process": "drilling", "resourceId": "D-01", "resourceName": "D-01", "start": serial - 2, "end": serial - 1.5, "quantity": 520, "recordedAt": f"{snapshot_day}T08:00:00Z"},
             {"process": "deburring", "resourceId": "B-01-S1", "resourceName": "B-01-S1", "start": serial - 1.5, "end": serial - 1, "quantity": 520, "recordedAt": f"{snapshot_day}T08:00:00Z"},
         ],
         "createdAt": f"{snapshot_day}T08:00:00Z", "updatedAt": f"{snapshot_day}T08:00:00Z"},
    ]
    snapshot = {
        "area": "torna",
        "capturedAt": f"{delivery_day}T18:00:00+03:00",
        "workOrders": [
            {"uretimNo": "320-OPEN", "product": "R902745116", "orderStatus": 10, "currentStage": "washing-buffer",
             "warehouse145hStatus": "read", "stages": [{"workCenterCode": "290", "goodQty": 460, "machineOutputs": ["private"]}],
             "warehouse145hDocuments": [{"lineId": "L-OPEN", "trace": "320-OPEN", "product": "R902745116", "source": "196",
                                         "destination": "145H", "cancellationCode": "0", "documentAt": delivery_day, "quantity": 460}]},
            {"uretimNo": "320-2600429", "product": "R902745116", "orderStatus": 2, "currentStage": "gkm-in-progress",
             "warehouse145hStatus": "read", "stages": [],
             "warehouse145hDocuments": [{"lineId": "L-429", "trace": "320-2600429", "product": "R902745116", "source": "196",
                                         "destination": "145H", "cancellationCode": "0", "documentAt": delivery_day, "quantity": 982}]},
        ],
    }
    monkeypatch.setattr(reports, "is_environment_allowed", lambda config: True)
    monkeypatch.setattr(reports, "get_latest_snapshot", lambda config, area: {"snapshot": snapshot})

    wide_scope = {"startDate": snapshot_day, "endDate": end_day}
    shared_req = {"expectedRevision": state["updatedAt"], **wide_scope}
    initial_preview = client.post("/api/delivery-plan/preview", json=shared_req)
    assert initial_preview.status_code == 200, initial_preview.text
    initial_report = initial_preview.json()["report"]
    assert initial_report["delivered"] == 1442
    assert initial_report["undatedQuantity"] == 60
    assert [row["id"] for row in initial_report["undated"]] == ["lot-open-wash"]
    assert [q for w, q in zip(initial_report["payload"]["weeks"], initial_report["payload"]["rows"][0]["weeklyQuantities"]) if w["kind"] == "carryover"] == [60]

    manual_dates = [{"id": "lot-open-wash", "date": delivery_day}]
    shared_req = {"expectedRevision": state["updatedAt"], **wide_scope, "manualDates": manual_dates}
    preview = client.post("/api/delivery-plan/preview", json=shared_req)
    assert preview.status_code == 200, preview.text
    snap = preview.json()
    report = snap["report"]
    assert report["delivered"] == 1442
    assert report["remaining"] == 60
    assert report["complete"] is True
    carryover = [q for w, q in zip(report["payload"]["weeks"], report["payload"]["rows"][0]["weeklyQuantities"]) if w["kind"] == "carryover"]
    assert carryover == [60]
    exported = client.post("/api/delivery-plan/export", json={**shared_req, "digest": snap["digest"], "calculationDate": snap["calculationDate"]})
    assert exported.status_code == 200, exported.text

    owner = CurrentUser(id="test-admin", name="Test Yöneticisi", email="admin@example.com", role="admin")
    scenario = collaboration.save_scenario({
        "id": "draft-live-145h", "name": "Live 145H Taslak", "notes": "",
        "worldRevision": state["updatedAt"], "seed": json.loads(json.dumps(state["seed"])), "result": {"state": "planned", "batches": [], "summary": {}},
    }, owner)
    draft_req = {"expectedRevision": state["updatedAt"], "scenarioId": scenario["id"], "scenarioRevision": scenario["revision"], **wide_scope}
    d_preview = client.post("/api/delivery-plan/preview", json=draft_req)
    assert d_preview.status_code == 200, d_preview.text
    d_snap = d_preview.json()
    assert d_snap["report"]["delivered"] == 1442
    assert d_snap["report"]["remaining"] == 60
    assert d_snap["report"]["complete"] is True
    d_exported = client.post("/api/delivery-plan/export", json={**draft_req, "digest": d_snap["digest"], "calculationDate": d_snap["calculationDate"]})
    assert d_exported.status_code == 200, d_exported.text

    snapshot["workOrders"].append({
        "uretimNo": "320-NEW", "product": "R902745116", "orderStatus": 10, "currentStage": "gkm-completed",
        "warehouse145hStatus": "read", "stages": [],
        "warehouse145hDocuments": [{"lineId": "L-NEW", "trace": "320-NEW", "product": "R902745116", "source": "196",
                                    "destination": "145H", "cancellationCode": "0", "documentAt": delivery_day, "quantity": 10}],
    })
    stale_export = client.post("/api/delivery-plan/export", json={**shared_req, "digest": snap["digest"], "calculationDate": snap["calculationDate"]})
    assert stale_export.status_code == 409


def test_weekly_closing_need_includes_backlog_and_matches_verified_workbook(saved, client):
    from datetime import date, timedelta

    state, scope = saved
    today = date.fromisoformat(scope["startDate"])
    monday = today - timedelta(days=today.weekday())
    seed = state["seed"]
    seed["productionHistory"][0]["completedQuantity"] = 60
    seed["customerDemand"] = {
        "sourceFile": "weekly.xlsx", "snapshotDate": monday.isoformat(),
        "weeks": [{"id": "w", "weekStart": monday.isoformat(), "weekEnd": (monday + timedelta(days=6)).isoformat()}],
        "products": [{"product": "PART-A", "family": "PISTON", "baselineBalance": -40,
                      "weeklyDemands": [{"weekId": "w", "quantity": 60, "balance": -100}]}],
    }
    request = {"expectedRevision": state["updatedAt"], **scope}
    preview = client.post("/api/delivery-plan/preview", json=request)
    assert preview.status_code == 200, preview.text
    snapshot = preview.json()
    week, = snapshot["report"]["weeklySummary"]
    assert (week["sourceNeed"], week["closingOpen"], week["coverage"]) == (100, 40, 0.6)
    exported = client.post("/api/delivery-plan/export", json={
        **request, "digest": snapshot["digest"], "calculationDate": snapshot["calculationDate"],
    })
    assert exported.status_code == 200, exported.text
    book = load_workbook(BytesIO(exported.content))
    weekly = book["Haftalık takip"]
    assert [cell.value for cell in weekly[2][2:]] == [60, 0, 100, 40, 40, 40, 0.6]
    assert weekly["I2"].number_format == "0.00%"
    assert book["Rapor doğrulaması"]["B5"].value == snapshot["digest"]


def test_active_plan_window_applies_to_shared_preview_and_verified_export(saved, client):
    from datetime import date, timedelta

    state, scope = saved
    today = date.fromisoformat(scope["startDate"])
    serial = (today - date(1899, 12, 30)).days
    state["seed"].update(schemaVersion=22, holidays=[], calendarEvents=[], restrictions=[], savedBatches=[])
    state["seed"]["products"] = [{"product": "R902745116", "diameter": "20", "batchSize": 100, "generalMachine": "C-01", "eligibleMachines": ["C-01"], "dailyRate": 300}]
    # A real route now requires a turning resource as well as the product code.
    state["seed"]["machines"] = [{"id": "C-01", "name": "C-01", "active": True, "shiftFactor": 3, "finishOffset": 0,
                                  "availableStart": serial, "planEnd": serial + 30, "rates": {"R902745116": 100},
                                  "note": "", "capacityFactor": 1, "currentJob": {"diameter": "", "workOrder": "", "quantity": 0, "remainingQuantity": 0, "product": "", "start": 0, "end": 0}}]
    seed = state["seed"]
    seed["manualBatches"] = [{
        "id": "pending", "sequence": 1, "product": "R902745116", "machineId": "C-01", "quantity": 100,
        "orderQuantity": 100, "start": serial, "end": serial + 0.5, "status": "planned", "diameter": "20",
        "batchSize": 100, "dailyRate": 100, "availableStart": serial, "planEnd": serial + 7, "setupHours": 0, "runHours": 12,
    }]
    seed["productionHistory"] = []
    seed["planNeedsRecalculation"] = True
    seed["orders"] = [{"id": "a", "product": "R902745116", "quantity": 100,
                       "dueDate": (today + timedelta(days=30)).isoformat()}]
    request = {"expectedRevision": state["updatedAt"], **scope, "endDate": (today + timedelta(days=10)).isoformat()}
    # Without an active run this machine can complete all 100 pieces in the period.
    assert client.post("/api/delivery-plan/preview", json={**request, "composedDraft": True}).status_code == 422
    before = client.post("/api/delivery-plan/preview", json=request).json()
    assert before["report"]["remaining"] == 100
    seed["activePlanRun"] = {
        "optimizationGoal": "earliest-finish", "createdAt": today.isoformat() + "T08:00:00Z",
        "scope": {"kind": "production-dates", "startDate": (today + timedelta(days=20)).isoformat(),
                  "endDate": (today + timedelta(days=30)).isoformat()},
    }
    original = json.dumps(state, sort_keys=True)
    preview = client.post("/api/delivery-plan/preview", json=request)
    assert preview.status_code == 200, preview.text
    snapshot = preview.json()
    assert snapshot["report"]["remaining"] == 0
    assert snapshot["report"]["total"] == 0
    event, = snapshot["report"]["events"]
    assert event["readyAt"] >= serial + 20
    assert event["quantity"] == 100
    exported = client.post("/api/delivery-plan/export", json={
        **request, "digest": snapshot["digest"], "calculationDate": snapshot["calculationDate"],
    })
    assert exported.status_code == 200, exported.text
    book = load_workbook(BytesIO(exported.content))
    assert book["Rapor doğrulaması"]["B5"].value == snapshot["digest"]
    assert json.dumps(state, sort_keys=True) == original
