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


def test_cnc_plus_three_export_has_separate_authority_and_preserves_actual_shipments(saved, client):
    from datetime import date, timedelta
    state, scope = saved
    today = date.fromisoformat(scope["startDate"])
    serial = (today - date(1899, 12, 30)).days
    state["seed"]["manualBatches"] = [{"id": "cnc-forecast", "sequence": 1, "product": "PART-A", "machineId": "C-01", "quantity": 100,
        "orderQuantity": 100, "start": serial - 4, "end": serial - 3 + 0.5, "status": "planned", "diameter": "20", "batchSize": 100,
        "dailyRate": 100, "availableStart": serial - 4, "planEnd": serial + 7, "setupHours": 0, "runHours": 12}]
    scope = {"startDate": scope["startDate"], "endDate": (today + timedelta(days=7)).isoformat()}
    request = {"expectedRevision": state["updatedAt"], **scope}
    before = json.dumps(state, sort_keys=True)
    preview = client.post("/api/delivery-plan/cnc-plus-three/preview", json=request)
    assert preview.status_code == 200, preview.text
    snapshot = preview.json()
    assert snapshot["report"]["remaining"] == 100
    assert snapshot["report"]["total"] == 180
    assert snapshot["report"]["events"][0]["readyAt"] == serial + 0.5
    response = client.post("/api/delivery-plan/cnc-plus-three/export", json={**request, "digest": snapshot["digest"], "calculationDate": snapshot["calculationDate"]})
    assert response.status_code == 200, response.text
    assert "CNC_3_Gun" in response.headers["Content-Disposition"]
    workbook = load_workbook(BytesIO(response.content))
    assert "CNC bitişi + 3 takvim günü" in workbook["Rapor doğrulaması"]["B6"].value
    assert json.dumps(state, sort_keys=True) == before
    ordinary = client.post("/api/delivery-plan/preview", json=request).json()
    assert ordinary["digest"] != snapshot["digest"]
    assert client.post("/api/delivery-plan/cnc-plus-three/export", json={**request, "digest": ordinary["digest"], "calculationDate": ordinary["calculationDate"]}).status_code == 409
    assert client.post("/api/delivery-plan/export", json={**request, "digest": snapshot["digest"], "calculationDate": snapshot["calculationDate"]}).status_code == 409
    assert client.post("/api/delivery-plan/cnc-plus-three/preview", json={**request, "expectedRevision": "stale"}).status_code == 409
    state["seed"]["manualBatches"][0]["end"] = 0
    invalid = client.post("/api/delivery-plan/cnc-plus-three/preview", json=request)
    assert invalid.status_code == 200
    assert invalid.json()["report"]["complete"] is False
    bad = invalid.json()
    assert client.post("/api/delivery-plan/cnc-plus-three/export", json={**request, "digest": bad["digest"], "calculationDate": bad["calculationDate"]}).status_code == 422


@pytest.mark.parametrize('endpoint', ['preview', 'export'])
def test_cnc_plus_three_filter_scope_rejects_before_report_computation(saved, client, monkeypatch, endpoint):
    state, scope = saved
    before = json.dumps(state, sort_keys=True)
    def forbidden(*args, **kwargs):
        pytest.fail('Filter CNC + 3 request reached report computation or workbook generation.')
    monkeypatch.setattr(main, 'report_snapshot', forbidden)
    monkeypatch.setattr(main, 'build_delivery_plan', forbidden)
    request = {'expectedRevision': state['updatedAt'], **scope}
    if endpoint == 'export':
        request.update(digest='a' * 64, calculationDate=scope['startDate'])
    response = client.post(f'/api/delivery-plan/cnc-plus-three/{endpoint}', headers={'X-Production-Area': 'cubuk-filtre'}, json=request)
    assert response.status_code == 422, response.text
    assert response.json()['detail'] == 'CNC + 3 gün raporu yalnız Piston üretim alanında kullanılabilir.'
    assert response.headers['x-production-area'] == 'cubuk-filtre'
    assert json.dumps(state, sort_keys=True) == before


def test_personal_draft_delivery_preview_and_export_use_composed_draft_and_enforce_revisions(saved, client):
    from datetime import date, timedelta
    from app import collaboration
    from app.auth import CurrentUser

    state, scope = saved
    today = date.fromisoformat(scope["startDate"])
    serial = (today - date(1899, 12, 30)).days
    draft_seed = json.loads(json.dumps(state["seed"]))
    draft_seed["manualBatches"] = [{
        "id": "draft-only-batch", "sequence": 1, "product": "PART-A", "machineId": "C-01", "quantity": 100,
        "orderQuantity": 100, "start": serial - 4, "end": serial - 3 + 0.5, "status": "planned", "diameter": "20",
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
    preview = client.post("/api/delivery-plan/cnc-plus-three/preview", json=req)
    assert preview.status_code == 200, preview.text
    snap = preview.json()
    assert snap["scenarioId"] == scenario["id"]
    assert snap["scenarioRevision"] == scenario["revision"]
    assert snap["report"]["remaining"] == 100
    assert snap["report"]["total"] == 180

    # Shared world (without draft batch) has 0 remaining, proving draft was composed
    shared_preview = client.post("/api/delivery-plan/cnc-plus-three/preview", json={"expectedRevision": state["updatedAt"], **wide_scope})
    assert shared_preview.status_code == 200
    assert shared_preview.json()["report"]["remaining"] == 0

    exported = client.post("/api/delivery-plan/cnc-plus-three/export", json={**req, "digest": snap["digest"], "calculationDate": snap["calculationDate"]})
    assert exported.status_code == 200, exported.text
    assert "Teslimat_Plani_Taslak_CNC_3_Gun_" in exported.headers["Content-Disposition"]
    workbook = load_workbook(BytesIO(exported.content))
    assert "Kişisel taslak" in workbook["Rapor doğrulaması"]["B6"].value

    # Stale scenario revision returns 409; partial pair returns 422
    assert client.post("/api/delivery-plan/cnc-plus-three/preview", json={**req, "scenarioRevision": scenario["revision"] + 1}).status_code == 409
    assert client.post("/api/delivery-plan/cnc-plus-three/preview", json={"expectedRevision": state["updatedAt"], "scenarioId": scenario["id"], **wide_scope}).status_code == 422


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
