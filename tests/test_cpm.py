"""Regression tests for isolated read-only CPM Piston snapshot store and collector routes."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.auth import create_test_session
from app.cpm.config import CpmError, validate_cpm_pilot_command, validate_store_path
from app.main import app


def _sample_piston_payload(
    *,
    captured_at: str = "2026-11-26T11:30:00+03:00",
    trigger_kind: str = "scheduled-15m",
    request_id: str | None = None,
    drilling_qty: float = 2010.0,
) -> dict:
    return {
        "schemaVersion": 1,
        "area": "torna",
        "company": "17",
        "collectorId": "mac-vpn-collector",
        "triggerKind": trigger_kind,
        "requestId": request_id,
        "startedAt": "2026-11-26T11:29:57+03:00",
        "capturedAt": captured_at,
        "rawMaterialScope": "141+320",
        "rawMaterials": [
            {
                "materialCode": "Z170004",
                "materialName": "[31CrMoV9V+SH+E] [Ø17,2mm]",
                "unit": "KG",
                "depot141Kg": 4708.0,
                "depot320Kg": 1936.93,
                "totalAvailableKg": 6644.93,
                "depot250Kg": 0.0,
                "depot960Kg": 0.0,
                "otherDepots": [],
            }
        ],
        "productStocks": [
            {
                "product": "R902745121",
                "drillingQueueQty": drilling_qty,
                "deburringQueueQty": 129.0,
                "gkmQueueQty": 0.0,
                "gkmCompletedQty": 1978.0,
                "finishedWarehouseQty": 1980.0,
                "consignmentQty": 1987.0,
                "scrapExcludedQty": 4300.0,
                "depots": [
                    {"depotCode": "320", "depotName": "320-Piston", "version": "010", "qty": drilling_qty},
                    {"depotCode": "320", "depotName": "320-Piston", "version": "040", "qty": 129.0},
                    {"depotCode": "196", "depotName": "196-Göz Kontrol", "version": "", "qty": 1978.0},
                    {"depotCode": "145", "depotName": "145-Ürün", "version": "000175", "qty": 1980.0},
                    {"depotCode": "800", "depotName": "800-Konsinye Depo", "version": "000175", "qty": 1987.0},
                ],
            }
        ],
        "workOrders": [
            {
                "uretimNo": "320-2600734",
                "product": "R902745121",
                "targetQty": 2010.0,
                "orderDate": "2026-11-10",
                "orderStatus": 2,
                "currentStage": "gkm-completed",
                "turningMachineCode": "249",
                "turningMachineName": "5-CITIZEN (Cincom)",
                "turningErpCode": "01-16-02-006",
                "turningProducedQty": 2025.0,
                "turningLastRunAt": "2026-11-19T14:55:00+03:00",
                "stages": [
                    {
                        "isemriNo": "UIE000134869",
                        "version": "010",
                        "workCenterCode": "010",
                        "workCenterName": "CNC TORNA",
                        "targetQty": 2010.0,
                        "producedQty": 2025.0,
                        "scrapQty": 0.0,
                        "opStatus": 20,
                        "lastMachineCode": "249",
                        "lastMachineName": "5-CITIZEN (Cincom)",
                        "lastErpCode": "01-16-02-006",
                        "lastRunAt": "2026-11-19T14:55:00+03:00",
                        "lastShift": "Vardiya1",
                    },
                    {
                        "isemriNo": "UIE000134866",
                        "version": "",
                        "workCenterCode": "290",
                        "workCenterName": "GÖZ KONTROL",
                        "targetQty": 2010.0,
                        "producedQty": 1993.0,
                        "scrapQty": 0.0,
                        "opStatus": 10,
                        "lastMachineCode": "72",
                        "lastMachineName": "GKM-3 TEKNOSKOP",
                        "lastErpCode": "01-21-16-003",
                        "lastRunAt": "2026-11-25T18:08:00+03:00",
                        "lastShift": "Vardiya2",
                    },
                ],
            }
        ],
        "parameters": {
            "bomWeights": [
                {
                    "product": "R902745121",
                    "materialCode": "Z170004",
                    "materialName": "[31CrMoV9V+SH+E] [Ø17,2mm]",
                    "grams": 74.45,
                    "unit": "GRAM",
                }
            ],
            "cycleTimes": [
                {
                    "product": "R902745121",
                    "version": "040",
                    "workCenterCode": "040",
                    "resourceCode": "358",
                    "resourceName": "TBT SL250-4 SELSA",
                    "erpWorkCenterCode": "01-16-09-003",
                    "cycleSeconds": 51.25,
                }
            ],
            "resources": [
                {
                    "resourceCode": "358",
                    "resourceName": "TBT SL250-4 SELSA",
                    "erpWorkCenterCode": "01-16-09-003",
                    "active": True,
                }
            ],
        },
    }


@pytest.fixture(autouse=True)
def initialized_planning_db():
    from app import database
    database.init_database()


@pytest.fixture
def cpm_env(monkeypatch, tmp_path):
    store_file = tmp_path / "cpm-source" / "piston_snapshots.sqlite"
    monkeypatch.setenv("CPM_ENABLED", "true")
    monkeypatch.setenv("CPM_COLLECTOR_TOKEN", "test-collector-secret-token")
    monkeypatch.setenv("CPM_REFRESH_INTERVAL_SECONDS", "900")
    monkeypatch.setenv("CPM_STORE_PATH", str(store_file))
    return store_file


def _auth_headers(role: str = "user", area: str = "torna") -> dict[str, str]:
    token = create_test_session("test-password", role=role)
    return {"Authorization": f"Bearer {token}", "X-Production-Area": area}


def test_urtrkh_scrap_exceeds_gross(monkeypatch):
    from scripts import cpm_piston_collector as collector

    def query(connection, sql, params=None):
        if "SELECT DISTINCT MALKOD FROM (" in sql:
            return [("TEST-P",)]
        if "GROUP BY URETIMNO" in sql:
            return [("320-1001", "TEST-P", 100, "2026-11-29", 1)]
        if "WITH LatestRuns AS" in sql:
            assert "dbo.URTRKH" in sql
            return [("320-1001", "IE-01", "010", 100, 10, "010", "Torna", 8, 1, 10,
                     "111", "C-01", "010", None, None, None, 12)]
        return []

    monkeypatch.setattr(collector, "_query", query)
    snapshot = collector.collect_piston_snapshot(None, collector_id="test", trigger_kind="scheduled-15m")
    order, = snapshot["workOrders"]
    stage, = order["stages"]
    assert [stage[key] for key in ("totalProducedQty", "scrapQty", "goodQty", "producedQty")] == [8, 12, 0, 0]
    assert [order[key] for key in ("turningTotalProducedQty", "turningScrapQty", "turningGoodQty", "turningProducedQty")] == [8, 12, 0, 0]


@pytest.mark.parametrize("area", ["torna", "cubuk-filtre"])
@pytest.mark.parametrize("kind", ["syncCpmWipLots", "syncCpmDownstreamMachines", "syncCpmSharedChargeCompletions", "syncCpmTurningProgress"])
def test_phase_one_write_boundary(monkeypatch, area, kind):
    monkeypatch.setenv("CPM_PILOT_MODE", "phase-1")
    command = {"kind": kind, "args": [[{"machineId": "C-03"}]]}
    if area == "torna" and kind in {"syncCpmTurningProgress", "syncCpmWipLots", "syncCpmDownstreamMachines"}:
        validate_cpm_pilot_command(area, command)
    else:
        with pytest.raises(ValueError, match="Faz 1 CPM pilot"):
            validate_cpm_pilot_command(area, command)

    monkeypatch.setenv("CPM_PILOT_MODE", "phase-1-strict")
    if area == "torna" and kind == "syncCpmTurningProgress":
        with pytest.raises(ValueError, match="C-01, C-10 ve C-13"):
            validate_cpm_pilot_command(area, command)
    else:
        with pytest.raises(ValueError, match="Faz 1 CPM pilot"):
            validate_cpm_pilot_command(area, command)


def test_read_stored_legacy_snapshot_without_good_or_gross(cpm_env):
    client = TestClient(app)
    legacy = _sample_piston_payload()
    order, = legacy["workOrders"]
    assert "turningGoodQty" not in order and "turningTotalProducedQty" not in order
    assert all("goodQty" not in stage and "totalProducedQty" not in stage for stage in order["stages"])
    receipt = client.post("/api/cpm/collector/ingest", json=legacy, headers={"X-CPM-Collector-Token": "test-collector-secret-token"})
    assert receipt.status_code == 200
    snapshot_id = receipt.json()["snapshotId"]
    with sqlite3.connect(cpm_env) as connection:
        assert connection.execute("UPDATE cpm_snapshots SET payload_json=? WHERE id=?", (json.dumps(legacy), snapshot_id)).rowcount == 1
    latest = client.get("/api/cpm/piston/latest", headers=_auth_headers())
    assert latest.status_code == 200
    assert latest.json()["status"]["lastSnapshot"]["snapshotId"] == snapshot_id
    restored, = latest.json()["snapshot"]["workOrders"]
    assert restored["uretimNo"] == order["uretimNo"]
    assert restored["turningProducedQty"] == order["turningProducedQty"]
    assert [stage["producedQty"] for stage in restored["stages"]] == [2025, 1993]


def test_cpm_routes_require_authentication_and_respect_disabled_default(monkeypatch, tmp_path):
    monkeypatch.delenv("CPM_ENABLED", raising=False)
    monkeypatch.setenv("CPM_STORE_PATH", str(tmp_path / "cpm.sqlite"))
    client = TestClient(app)

    assert client.get("/api/cpm/status").status_code == 401
    assert client.get("/api/cpm/piston/latest").status_code == 401
    assert client.post("/api/cpm/refresh-request").status_code == 401

    resp = client.get("/api/cpm/status", headers=_auth_headers())
    assert resp.status_code == 200
    assert resp.headers.get("cache-control") == "no-store"
    assert resp.json()["enabled"] is False
    assert client.post("/api/cpm/refresh-request", headers=_auth_headers("planner")).status_code == 503


def test_collector_token_auth_rejects_missing_wrong_or_browser_jwt(cpm_env):
    client = TestClient(app)
    payload = _sample_piston_payload()

    assert client.post("/api/cpm/collector/ingest", json=payload).status_code == 401
    assert client.post(
        "/api/cpm/collector/ingest",
        json=payload,
        headers={"X-CPM-Collector-Token": "wrong-token"},
    ).status_code == 401
    # Browser JWT must never work as collector token
    assert client.post(
        "/api/cpm/collector/ingest",
        json=payload,
        headers=_auth_headers(role="admin"),
    ).status_code == 401


def test_ingest_deduplication_leading_zeros_and_failure_preserves_last_snapshot(cpm_env):
    client = TestClient(app)
    collector_headers = {"X-CPM-Collector-Token": "test-collector-secret-token"}
    payload = _sample_piston_payload()

    first = client.post("/api/cpm/collector/ingest", json=payload, headers=collector_headers)
    assert first.status_code == 200
    first_body = first.json()
    assert first_body["deduplicated"] is False
    assert first_body["counts"]["workOrders"] == 1

    # Replaying identical snapshot returns the same snapshotId without duplicating
    replay = client.post("/api/cpm/collector/ingest", json=payload, headers=collector_headers)
    assert replay.status_code == 200
    assert replay.json()["deduplicated"] is True
    assert replay.json()["snapshotId"] == first_body["snapshotId"]

    # Recording a collector failure keeps the previous accepted snapshot intact
    fail = client.post(
        "/api/cpm/collector/failure",
        json={
            "collectorId": "mac-vpn-collector",
            "area": "torna",
            "triggerKind": "scheduled-15m",
            "errorCode": "vpn-closed",
            "errorMessage": "SELSA VPN tüneli kapalı.",
        },
        headers=collector_headers,
    )
    assert fail.status_code == 200

    latest = client.get("/api/cpm/piston/latest", headers=_auth_headers())
    assert latest.status_code == 200
    data = latest.json()
    assert data["status"]["lastAttempt"]["status"] == "failed"
    assert data["status"]["lastAttempt"]["errorCode"] == "vpn-closed"
    assert data["status"]["lastSnapshot"]["snapshotId"] == first_body["snapshotId"]
    # Leading zeros and separate GKM completed column survive intact
    stock_row = data["snapshot"]["productStocks"][0]
    assert stock_row["gkmCompletedQty"] == 1978.0
    assert stock_row["depots"][0]["version"] == "010"
    assert stock_row["depots"][2]["version"] == ""
    assert stock_row["depots"][3]["version"] == "000175"


def test_on_demand_refresh_request_errors_when_offline_or_vpn_closed_and_completes_when_online(cpm_env):
    client = TestClient(app)
    collector_headers = {"X-CPM-Collector-Token": "test-collector-secret-token"}

    # Offline collector -> immediate 503 error
    offline_req = client.post("/api/cpm/refresh-request", headers=_auth_headers("planner"))
    assert offline_req.status_code == 503
    assert offline_req.json()["detail"]["code"] == "collector-offline"

    # Heartbeat with VPN closed -> still immediate 503 error (vpn-disconnected)
    hb_vpn_closed = client.post(
        "/api/cpm/collector/heartbeat",
        json={
            "collectorId": "mac-vpn-collector",
            "area": "torna",
            "vpnConnected": False,
            "intervalSeconds": 900,
        },
        headers=collector_headers,
    )
    assert hb_vpn_closed.status_code == 200
    assert hb_vpn_closed.json()["pendingRequest"] is None

    vpn_req = client.post("/api/cpm/refresh-request", headers=_auth_headers("planner"))
    assert vpn_req.status_code == 503
    assert vpn_req.json()["detail"]["code"] == "vpn-disconnected"

    # Heartbeat with VPN open marks collector ready
    hb_online = client.post(
        "/api/cpm/collector/heartbeat",
        json={
            "collectorId": "mac-vpn-collector",
            "area": "torna",
            "vpnConnected": True,
            "intervalSeconds": 900,
            "nextScheduledAt": "2026-11-26T11:45:00+03:00",
        },
        headers=collector_headers,
    )
    assert hb_online.status_code == 200
    assert hb_online.json()["pendingRequest"] is None

    # Now on-demand refresh succeeds and queues pending request
    req1 = client.post("/api/cpm/refresh-request", headers=_auth_headers("planner"))
    assert req1.status_code == 200
    req_id = req1.json()["requestId"]
    assert req1.json()["status"] == "pending"
    assert req1.json()["deduplicated"] is False

    # Rapid second click deduplicates to same pending request
    req2 = client.post("/api/cpm/refresh-request", headers=_auth_headers("planner"))
    assert req2.status_code == 200
    assert req2.json()["requestId"] == req_id
    assert req2.json()["deduplicated"] is True

    # Next online heartbeat claims the pending request
    hb_claim = client.post(
        "/api/cpm/collector/heartbeat",
        json={
            "collectorId": "mac-vpn-collector",
            "area": "torna",
            "vpnConnected": True,
            "intervalSeconds": 900,
            "nextScheduledAt": "2026-11-26T11:45:00+03:00",
        },
        headers=collector_headers,
    )
    assert hb_claim.status_code == 200
    assert hb_claim.json()["pendingRequest"]["requestId"] == req_id

    # Ingesting with requestId completes the request
    ing = client.post(
        "/api/cpm/collector/ingest",
        json=_sample_piston_payload(trigger_kind="on-demand", request_id=req_id),
        headers=collector_headers,
    )
    assert ing.status_code == 200
    status = client.get("/api/cpm/status", headers=_auth_headers()).json()
    assert status["activeRequest"]["status"] == "completed"
    assert status["activeRequest"]["snapshotId"] == ing.json()["snapshotId"]
    assert status["collector"]["online"] is True
    assert status["collector"]["vpnConnected"] is True


def test_cpm_telegram_alerts_respect_cooldown_and_send_single_recovery(cpm_env, monkeypatch):
    from app.cpm import alerts

    sent: list[tuple[str, str, str]] = []
    monkeypatch.setattr(alerts, "_dispatch_telegram", lambda token, chat_id, text: sent.append((token, chat_id, text)))
    client = TestClient(app)
    collector_headers = {"X-CPM-Collector-Token": "test-collector-secret-token"}

    # Unconfigured by default -> no alert dispatched
    assert client.post("/api/cpm/refresh-request", headers=_auth_headers("planner")).status_code == 503
    assert sent == []

    # Enable Telegram env vars
    monkeypatch.setenv("CPM_ALERT_TELEGRAM_BOT_TOKEN", "bot-token-test")
    monkeypatch.setenv("CPM_ALERT_TELEGRAM_CHAT_ID", "123456")
    monkeypatch.setenv("CPM_ALERT_COOLDOWN_SECONDS", "1800")

    # Offline refresh error -> sends 1 alert
    assert client.post("/api/cpm/refresh-request", headers=_auth_headers("planner")).status_code == 503
    assert len(sent) == 1
    assert "collector-offline" in sent[0][2]

    # Repeated identical error within cooldown -> suppressed (no spam)
    assert client.post("/api/cpm/refresh-request", headers=_auth_headers("planner")).status_code == 503
    assert len(sent) == 1

    # Different error (scheduled 15m failure) -> notifies
    fail = client.post(
        "/api/cpm/collector/failure",
        json={
            "collectorId": "mac-vpn-collector",
            "area": "torna",
            "triggerKind": "scheduled-15m",
            "errorCode": "vpn-closed",
            "errorMessage": "SELSA VPN tüneli kapalı.",
        },
        headers=collector_headers,
    )
    assert fail.status_code == 200
    assert len(sent) == 2
    assert "15 dk otomatik çekim" in sent[1][2]
    assert "vpn-closed" in sent[1][2]

    # Successful snapshot ingest -> sends single recovery message
    ing1 = client.post("/api/cpm/collector/ingest", json=_sample_piston_payload(), headers=collector_headers)
    assert ing1.status_code == 200
    assert len(sent) == 3
    assert "Geri Geldi" in sent[2][2]

    # Next successful ingest -> no duplicate recovery message
    ing2 = client.post(
        "/api/cpm/collector/ingest",
        json=_sample_piston_payload(captured_at="2026-11-26T11:45:00+03:00"),
        headers=collector_headers,
    )
    assert ing2.status_code == 200
    assert len(sent) == 3


def test_payload_validation_rejects_mismatched_raw_material_total_and_duplicate_keys(cpm_env):
    client = TestClient(app)
    collector_headers = {"X-CPM-Collector-Token": "test-collector-secret-token"}

    bad_total = _sample_piston_payload()
    bad_total["rawMaterials"][0]["totalAvailableKg"] = 999.0
    assert client.post("/api/cpm/collector/ingest", json=bad_total, headers=collector_headers).status_code == 422

    dup_prod = _sample_piston_payload()
    dup_prod["productStocks"].append(dict(dup_prod["productStocks"][0]))
    assert client.post("/api/cpm/collector/ingest", json=dup_prod, headers=collector_headers).status_code == 422


def test_cpm_ingest_leaves_operational_planning_database_unchanged_and_rejects_aliasing(cpm_env, monkeypatch):
    from app.config import settings

    monkeypatch.setenv("CPM_SERVER_AUTO_SYNC", "false")
    with pytest.raises(CpmError):
        validate_store_path(settings.database_path)

    client = TestClient(app)
    collector_headers = {"X-CPM-Collector-Token": "test-collector-secret-token"}
    db_file = Path(settings.database_path)
    before_state = client.get("/api/planning-state", headers=_auth_headers()).text
    before_hash = hashlib.sha256(db_file.read_bytes()).hexdigest() if db_file.exists() else None

    assert client.post("/api/cpm/collector/ingest", json=_sample_piston_payload(), headers=collector_headers).status_code == 200
    assert client.get("/api/cpm/piston/latest", headers=_auth_headers()).status_code == 200
    # Offline refresh returns 503 without touching operational DB
    assert client.post("/api/cpm/refresh-request", headers=_auth_headers("planner")).status_code == 503
    # Online refresh returns 200 without touching operational DB
    assert client.post(
        "/api/cpm/collector/heartbeat",
        json={"collectorId": "mac-vpn-collector", "area": "torna", "vpnConnected": True, "intervalSeconds": 900},
        headers=collector_headers,
    ).status_code == 200
    assert client.post("/api/cpm/refresh-request", headers=_auth_headers("planner")).status_code == 200

    after_state = client.get("/api/planning-state", headers=_auth_headers()).text
    assert after_state == before_state
    if before_hash is not None:
        assert hashlib.sha256(db_file.read_bytes()).hexdigest() == before_hash


def test_cpm_collector_ingest_accepts_gzip_and_rejects_corrupt_or_unsupported_encoding(cpm_env):
    import gzip
    import json as _json

    client = TestClient(app)
    collector_headers = {"X-CPM-Collector-Token": "test-collector-secret-token"}
    payload = _sample_piston_payload()
    compressed = gzip.compress(_json.dumps(payload, ensure_ascii=False).encode("utf-8"))

    # Valid gzip ingest succeeds and deduplicates identically to plain JSON
    gz_resp = client.post(
        "/api/cpm/collector/ingest",
        content=compressed,
        headers={
            **collector_headers,
            "Content-Type": "application/json",
            "Content-Encoding": "gzip",
        },
    )
    assert gz_resp.status_code == 200, gz_resp.text
    gz_body = gz_resp.json()
    assert gz_body["deduplicated"] is False

    plain_resp = client.post("/api/cpm/collector/ingest", json=payload, headers=collector_headers)
    assert plain_resp.status_code == 200
    assert plain_resp.json()["deduplicated"] is True
    assert plain_resp.json()["snapshotId"] == gz_body["snapshotId"]

    # Corrupt gzip returns 400
    bad_gz = client.post(
        "/api/cpm/collector/ingest",
        content=b"not-a-valid-gzip-stream",
        headers={
            **collector_headers,
            "Content-Type": "application/json",
            "Content-Encoding": "gzip",
        },
    )
    assert bad_gz.status_code == 400
    assert bad_gz.json()["detail"]["code"] == "invalid-gzip"

    # Unsupported Content-Encoding returns 415
    bad_enc = client.post(
        "/api/cpm/collector/ingest",
        content=b"{}",
        headers={
            **collector_headers,
            "Content-Type": "application/json",
            "Content-Encoding": "br",
        },
    )
    assert bad_enc.status_code == 415
    assert bad_enc.json()["detail"]["code"] == "unsupported-encoding"


def test_cpm_collector_stage_completion_uses_good_qty_and_downstream_start(cpm_env):
    import importlib.util
    from pathlib import Path

    script_path = Path(__file__).resolve().parents[1] / "scripts" / "cpm_piston_collector.py"
    spec = importlib.util.spec_from_file_location("cpm_piston_collector_under_test", script_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # C-13 live case: Hedef=2020, Toplam=1861, Iskarta=6 -> Uygun=1855, OPDURUM=10, 040 not started
    # Must remain turning-in-progress (no 90% premature completion shortcut).
    c13_stages = [
        {"workCenterCode": "010", "targetQty": 2020.0, "totalProducedQty": 1861.0, "scrapQty": 6.0, "goodQty": 1855.0, "producedQty": 1855.0, "opStatus": 10},
        {"workCenterCode": "040", "targetQty": 2020.0, "totalProducedQty": 0.0, "scrapQty": 0.0, "goodQty": 0.0, "producedQty": 0.0, "opStatus": 0},
    ]
    assert mod._derive_wo_stage(c13_stages) == "turning-in-progress"

    # Gross produced hits target (2020) with 15 scrap -> Uygun=2005 < 2020, OPDURUM=10 -> still in progress!
    gross_only_stages = [
        {"workCenterCode": "010", "targetQty": 2020.0, "totalProducedQty": 2020.0, "scrapQty": 15.0, "goodQty": 2005.0, "producedQty": 2005.0, "opStatus": 10},
        {"workCenterCode": "040", "targetQty": 2020.0, "totalProducedQty": 0.0, "scrapQty": 0.0, "goodQty": 0.0, "producedQty": 0.0, "opStatus": 0},
    ]
    assert mod._derive_wo_stage(gross_only_stages) == "turning-in-progress"

    # C-01 live case: Hedef=2010, Toplam=2066, Iskarta=56 -> Uygun=2010, OPDURUM=20 -> drilling-queue
    c01_stages = [
        {"workCenterCode": "010", "targetQty": 2010.0, "totalProducedQty": 2066.0, "scrapQty": 56.0, "goodQty": 2010.0, "producedQty": 2010.0, "opStatus": 20},
        {"workCenterCode": "040", "targetQty": 2010.0, "totalProducedQty": 0.0, "scrapQty": 0.0, "goodQty": 0.0, "producedQty": 0.0, "opStatus": 0},
    ]
    assert mod._derive_wo_stage(c01_stages) == "drilling-queue"

    # C-03 live case: closed under target (OPDURUM=20, Uygun=1012 < 1020) -> drilling-queue
    c03_stages = [
        {"workCenterCode": "010", "targetQty": 1020.0, "totalProducedQty": 1036.0, "scrapQty": 24.0, "goodQty": 1012.0, "producedQty": 1012.0, "opStatus": 20},
        {"workCenterCode": "040", "targetQty": 1020.0, "totalProducedQty": 0.0, "scrapQty": 0.0, "goodQty": 0.0, "producedQty": 0.0, "opStatus": 0},
    ]
    assert mod._derive_wo_stage(c03_stages) == "drilling-queue"

    # 320-2600849 live case: 010 OPDURUM=10 under target (Uygun=984/1000), but 040 already started -> drilling-in-progress
    downstream_started_stages = [
        {"workCenterCode": "010", "targetQty": 1000.0, "totalProducedQty": 996.0, "scrapQty": 12.0, "goodQty": 984.0, "producedQty": 984.0, "opStatus": 10},
        {"workCenterCode": "040", "targetQty": 1000.0, "totalProducedQty": 984.0, "scrapQty": 0.0, "goodQty": 984.0, "producedQty": 984.0, "opStatus": 10},
    ]
    assert mod._derive_wo_stage(downstream_started_stages) == "drilling-in-progress"

    # Ingest accepts explicit totalProducedQty / goodQty / turningScrapQty fields cleanly
    client = TestClient(app)
    collector_headers = {"X-CPM-Collector-Token": "test-collector-secret-token"}
    payload = _sample_piston_payload()
    wo = payload["workOrders"][0]
    wo["turningProducedQty"] = 2010.0
    wo["turningTotalProducedQty"] = 2066.0
    wo["turningGoodQty"] = 2010.0
    wo["turningScrapQty"] = 56.0
    wo["stages"][0]["producedQty"] = 2010.0
    wo["stages"][0]["totalProducedQty"] = 2066.0
    wo["stages"][0]["goodQty"] = 2010.0
    wo["stages"][0]["scrapQty"] = 56.0
    res = client.post("/api/cpm/collector/ingest", json=payload, headers=collector_headers)
    assert res.status_code == 200, res.text
    latest = client.get("/api/cpm/latest", headers=_auth_headers()).json()["snapshot"]
    stored_wo = latest["workOrders"][0]
    assert stored_wo["turningTotalProducedQty"] == 2066.0
    assert stored_wo["turningGoodQty"] == 2010.0
    assert stored_wo["turningScrapQty"] == 56.0
    assert stored_wo["stages"][0]["totalProducedQty"] == 2066.0
    assert stored_wo["stages"][0]["goodQty"] == 2010.0


def test_cpm_pilot_guard_allows_auto_completions_for_torna_and_blocks_filter(monkeypatch):
    from app.cpm.config import validate_cpm_pilot_command

    auto_cmd = {
        "kind": "syncCpmTurningAutoCompletions",
        "args": [[{"machineId": "C-04", "workOrder": "320-2600921"}]],
    }

    monkeypatch.setenv("CPM_PILOT_MODE", "phase-1")
    # Allowed for all Piston (torna) lathes in Phase 1
    validate_cpm_pilot_command("torna", auto_cmd)
    # Blocked for Çubuk Filtre in Phase 1
    with pytest.raises(ValueError, match="Çubuk Filtre"):
        validate_cpm_pilot_command("cubuk-filtre", auto_cmd)

    # Strict 3-machine mode allows C-01 and blocks C-04
    monkeypatch.setenv("CPM_PILOT_MODE", "phase-1-strict")
    validate_cpm_pilot_command(
        "torna",
        {"kind": "syncCpmTurningAutoCompletions", "args": [[{"machineId": "C-01"}]]},
    )
    with pytest.raises(ValueError, match="C-01, C-10 ve C-13"):
        validate_cpm_pilot_command("torna", auto_cmd)


def test_batch1_schema_extensions_validate_and_round_trip(cpm_env):
    client = TestClient(app)
    collector_headers = {"X-CPM-Collector-Token": "test-collector-secret-token"}

    payload = _sample_piston_payload()
    wo = payload["workOrders"][0]
    wo["warehouseTransferredQty"] = 1950.0
    wo["warehouseLastTransferAt"] = "2026-11-26T10:45:00+03:00"
    wo["stages"][1]["machineOutputs"] = [
        {
            "machineCode": "72",
            "machineName": "GKM-3 TEKNOSKOP",
            "erpCode": "01-21-16-003",
            "producedQty": 1000.0,
            "totalProducedQty": 1005.0,
            "goodQty": 1000.0,
            "scrapQty": 5.0,
            "runCount": 2,
            "lastRunAt": "2026-11-25T14:00:00+03:00",
        },
        {
            "machineCode": "73",
            "machineName": "GKM-4 TEKNOSKOP",
            "erpCode": "01-21-16-004",
            "producedQty": 993.0,
            "totalProducedQty": 993.0,
            "goodQty": 993.0,
            "scrapQty": 0.0,
            "runCount": 1,
            "lastRunAt": "2026-11-25T18:08:00+03:00",
        },
    ]
    payload["nonPistonMachineActivities"] = [
        {
            "machineCode": "249",
            "machineName": "5-CITIZEN (Cincom)",
            "uretimNo": "ARGE-260012",
            "product": "PROTO-99",
            "lastRunAt": "2026-11-26T09:15:00+03:00",
        }
    ]

    res = client.post("/api/cpm/collector/ingest", json=payload, headers=collector_headers)
    assert res.status_code == 200, res.text

    latest = client.get("/api/cpm/piston/latest", headers=_auth_headers()).json()["snapshot"]
    stored_wo = latest["workOrders"][0]
    assert stored_wo["warehouseTransferredQty"] == 1950.0
    assert stored_wo["warehouseLastTransferAt"] == "2026-11-26T10:45:00+03:00"
    assert len(stored_wo["stages"][1]["machineOutputs"]) == 2
    assert stored_wo["stages"][1]["machineOutputs"][0]["machineCode"] == "72"
    assert stored_wo["stages"][0]["machineOutputs"] == []
    assert latest["nonPistonMachineActivities"] == payload["nonPistonMachineActivities"]

    # Negative warehouseTransferredQty must be rejected
    bad_wh = _sample_piston_payload()
    bad_wh["workOrders"][0]["warehouseTransferredQty"] = -5.0
    assert client.post("/api/cpm/collector/ingest", json=bad_wh, headers=collector_headers).status_code == 422

    # More than 16 machineOutputs on a stage must be rejected
    bad_stage = _sample_piston_payload()
    bad_stage["workOrders"][0]["stages"][1]["machineOutputs"] = [
        {"machineCode": f"M-{i}", "producedQty": 10.0, "scrapQty": 0.0, "runCount": 1}
        for i in range(17)
    ]
    assert client.post("/api/cpm/collector/ingest", json=bad_stage, headers=collector_headers).status_code == 422


def test_collector_status_prefers_online_connected_collector_over_disconnected_peer(cpm_env):
    """A healthy LAN collector must not be overridden by a newer heartbeat from a VPN-down peer."""
    from datetime import datetime, timedelta, timezone
    from app.cpm.config import load_config
    from app.cpm.store import open_store

    client = TestClient(app)
    token_hdr = {"X-CPM-Collector-Token": "test-collector-secret-token"}

    # 1. Healthy LAN collector posts heartbeat (vpnConnected=True)
    res_lan = client.post(
        "/api/cpm/collector/heartbeat",
        json={
            "collectorId": "selsa-lan-collector",
            "area": "torna",
            "vpnConnected": True,
            "intervalSeconds": 900,
            "nextScheduledAt": "2026-12-10T15:15:00+03:00",
            "lastError": None,
        },
        headers=token_hdr,
    )
    assert res_lan.status_code == 200

    # 2. Secondary VPN-down collector posts a NEWER heartbeat (vpnConnected=False)
    res_pi = client.post(
        "/api/cpm/collector/heartbeat",
        json={
            "collectorId": "chino-pi-collector",
            "area": "torna",
            "vpnConnected": False,
            "intervalSeconds": 900,
            "nextScheduledAt": "2026-12-10T15:15:00+03:00",
            "lastError": "SELSA VPN tüneli kapalı.",
        },
        headers=token_hdr,
    )
    assert res_pi.status_code == 200

    # Status must prefer the online connected LAN collector, NOT the disconnected Pi
    status = client.get("/api/cpm/status", headers=_auth_headers()).json()
    assert status["collector"]["online"] is True
    assert status["collector"]["vpnConnected"] is True
    assert status["collector"]["collectorId"] == "selsa-lan-collector"
    assert status["collector"]["lastError"] is None

    # On-demand refresh must succeed (not fail with vpn-disconnected)
    refresh = client.post("/api/cpm/refresh-request", headers=_auth_headers("planner"))
    assert refresh.status_code == 200, refresh.text
    assert refresh.json()["status"] == "pending"
    assert refresh.json()["vpnConnected"] is True

    # 3. Even 180s into a multi-area SQL pull (< 240s online window), LAN collector stays online
    stale_180s = (datetime.now(timezone.utc) - timedelta(seconds=180)).isoformat()
    with open_store(load_config()) as conn:
        conn.execute(
            "UPDATE cpm_collector_heartbeats SET last_seen_at = ? WHERE collector_id = 'selsa-lan-collector' AND area = 'torna'",
            (stale_180s,),
        )
    status_mid_pull = client.get("/api/cpm/status", headers=_auth_headers()).json()
    assert status_mid_pull["collector"]["online"] is True
    assert status_mid_pull["collector"]["vpnConnected"] is True
    assert status_mid_pull["collector"]["collectorId"] == "selsa-lan-collector"

    # 4. Ingesting a snapshot refreshes the existing daemon heartbeat timestamp
    payload = _sample_piston_payload()
    payload["collectorId"] = "selsa-lan-collector"
    ingest = client.post("/api/cpm/collector/ingest", json=payload, headers=token_hdr)
    assert ingest.status_code == 200, ingest.text
    status_after_ingest = client.get("/api/cpm/status", headers=_auth_headers()).json()
    assert status_after_ingest["collector"]["lastSeenAt"] > stale_180s


def test_cpm_ingest_server_auto_sync_is_atomic_and_idempotent(cpm_env, monkeypatch, tmp_path):
    from dataclasses import replace
    from app import config as app_config, database, main, production_area as area_module
    from app.cpm import auto_sync as cpm_auto_sync, config as cpm_config

    isolated_db = tmp_path / "auto-sync-app.sqlite"
    isolated_settings = replace(
        app_config.settings,
        database_path=isolated_db,
        upload_dir=tmp_path / "uploads",
    )
    for mod in (app_config, database, main, area_module, cpm_config, cpm_auto_sync):
        monkeypatch.setattr(mod, "settings", isolated_settings)

    monkeypatch.setenv("CPM_PILOT_MODE", "phase-1")
    database.init_database()
    fixture_seed = json.loads((Path(__file__).parent / "fixtures" / "collaboration.json").read_text())["seed"]
    fixture_seed["rawMaterialSettings"] = {"scrapPercent": 2, "stockDate": "", "stocks": []}
    fixture_seed["planNeedsRecalculation"] = False
    opening = database.save_planning_state(
        fixture_seed,
        mode="planning",
        actor_id="test-admin",
        actor_name="Test Yöneticisi",
        can_manage_settings=True,
        flow_settings_version=1,
        route_placement_version=1,
        production_split_version=1,
        process_wait_settings_version=1,
        stock_planning_version=1,
        monthly_planning_version=1,
    )
    before_revision = opening["updatedAt"]

    client = TestClient(app)
    token_hdr = {"X-CPM-Collector-Token": "test-collector-secret-token"}
    payload = _sample_piston_payload()
    payload["workOrders"] = []
    payload["productStocks"] = []

    # Keep the plan-neutral raw-material control separate from the rate change below.
    drilling_cycles = payload["parameters"]["cycleTimes"]
    payload["parameters"]["cycleTimes"] = []

    ingest_res = client.post("/api/cpm/collector/ingest", json=payload, headers=token_hdr)
    assert ingest_res.status_code == 200, ingest_res.text
    ingest_body = ingest_res.json()
    assert ingest_body["autoSync"]["status"] == "applied"
    assert "raw-materials" in ingest_body["autoSync"]["appliedSteps"]
    applied_revision = ingest_body["autoSync"]["worldRevision"]
    assert applied_revision and applied_revision != before_revision

    status_body = client.get("/api/cpm/status", headers=_auth_headers()).json()
    assert status_body["serverAutoSync"] is True
    assert status_body["lastAutoSync"]["status"] == "applied"
    assert status_body["lastAutoSync"]["snapshotId"] == ingest_body["snapshotId"]
    assert status_body["lastAutoSync"]["worldRevision"] == applied_revision

    state_res = client.get("/api/planning-state", headers=_auth_headers())
    assert state_res.status_code == 200
    state_body = state_res.json()
    assert state_body["updatedAt"] == applied_revision
    stocks = {row["materialCode"]: row for row in state_body["seed"]["rawMaterialSettings"]["stocks"]}
    assert stocks["Z170004"]["kg"] == 6644.93
    assert stocks["Z170004"]["provenance"]["source"] == "cpm-auto"

    with database.connection() as db:
        cmd_row = db.execute(
            "SELECT kind, actor_id, base_revision, result_revision FROM production_commands WHERE result_revision=?",
            (applied_revision,),
        ).fetchone()
        assert cmd_row is not None
        assert cmd_row["kind"] == "cpmServerAutoSync"
        assert cmd_row["actor_id"] == "system:cpm-auto-sync"
        assert cmd_row["base_revision"] == before_revision

    collab_status = client.get(
        "/api/collaboration/status",
        params={"baseWorldRevision": before_revision},
        headers=_auth_headers(),
    )
    assert collab_status.status_code == 200
    assert collab_status.json()["planChanged"] is False

    replay_res = client.post("/api/cpm/collector/ingest", json=payload, headers=token_hdr)
    assert replay_res.status_code == 200
    replay_body = replay_res.json()
    assert replay_body["deduplicated"] is True
    assert replay_body["autoSync"]["status"] == "skipped"
    assert replay_body["autoSync"]["reason"] == "already-synced"
    assert client.get("/api/planning-state", headers=_auth_headers()).json()["updatedAt"] == applied_revision

    # Only a newer capture changes the configured rate. A delayed retry cannot undo it.
    payload["capturedAt"] = "2026-11-26T11:45:00+03:00"
    payload["parameters"]["cycleTimes"] = [*drilling_cycles, {
        "product": "R902745116", "version": "010", "workCenterCode": "010",
        "resourceCode": "248", "resourceName": "CITIZEN 4",
        "erpWorkCenterCode": "01-16-02-005", "cycleSeconds": 100,
    }]
    synced = client.post("/api/cpm/collector/ingest", json=payload, headers=token_hdr).json()["autoSync"]
    assert "cycle-rates" in synced["appliedSteps"], synced
    payload["capturedAt"] = "2026-11-26T11:36:00+03:00"
    payload["parameters"]["cycleTimes"][-1]["cycleSeconds"] = 50
    delayed = client.post("/api/cpm/collector/ingest", json=payload, headers=token_hdr).json()["autoSync"]
    assert "cycle-rates" not in delayed["appliedSteps"]
    saved = client.get("/api/planning-state", headers=_auth_headers()).json()["seed"]
    machine = next(m for m in saved["machines"] if m["id"] == "C-04")
    assert machine["rates"]["R902745116"] == 214
    assert saved["planNeedsRecalculation"] is True

    # Guard checks for manual syncCpmRawMaterials command
    op_cmd = client.post(
        "/api/production/commands",
        headers=_auth_headers(role="operator", area="torna"),
        json={"requestId": "req-raw-op-1", "expectedBasis": "0" * 64, "command": {"kind": "syncCpmRawMaterials", "args": []}},
    )
    assert op_cmd.status_code == 403

    filter_cmd = client.post(
        "/api/production/commands",
        headers=_auth_headers(role="admin", area="cubuk-filtre"),
        json={"requestId": "req-raw-filter-1", "expectedBasis": "0" * 64, "command": {"kind": "syncCpmRawMaterials", "args": []}},
    )
    assert filter_cmd.status_code == 422

    validate_cpm_pilot_command("torna", {"kind": "syncCpmRawMaterials", "args": []})
    monkeypatch.setenv("CPM_PILOT_MODE", "phase-1-strict")
    validate_cpm_pilot_command("torna", {"kind": "syncCpmRawMaterials", "args": []})


def test_cycle_history_is_scoped_and_outlives_rotated_snapshots(cpm_env, monkeypatch):
    from app.cpm import store
    from app.cpm.config import load_config
    from app.cpm.models import CpmPistonSnapshotPayload
    monkeypatch.setattr(store, "MAX_RETAINED_SNAPSHOTS", 2)
    for day, seconds in enumerate([13, 14, 14, 15, 13, 16], 1):
        payload = _sample_piston_payload(captured_at=f"2026-12-{day:02}T11:30:00+03:00")
        rows = payload["parameters"]["cycleTimes"]
        rows[0]["cycleSeconds"] = seconds
        rows.append(dict(rows[0], resourceCode="359", cycleSeconds=17))
        snapshot = CpmPistonSnapshotPayload.model_validate(payload)
        store.ingest_snapshot(load_config(), snapshot)
        store.ingest_snapshot(load_config(), snapshot)
    client = TestClient(app)
    url = "/api/cpm/cycle-history"
    assert client.get(url).status_code in (401, 403)
    headers = _auth_headers(role="admin")
    info = client.get(url, headers=headers).json()
    assert info["recent"] == ["R902745121"]
    assert info["product"] == "R902745121"
    assert len(info["rows"]) == 6
    assert [r["seconds"] for r in info["changes"]] == [16, 13, 15, 14]
    assert [r["previous"] for r in info["changes"]] == [13, 15, 14, 13]
    detail = client.get(url + "?product=R902745121", headers=headers).json()
    assert [r["seconds"] for r in detail["rows"] if r["machine"] == "358"] == [13, 14, 15, 13, 16]
    assert len(detail["rows"]) == 6
    empty = store.cycle_history(load_config(), "cubuk-filtre", "")
    assert empty["products"] == []
    assert empty["product"] == ""
    assert empty["changes"] == []


def test_cycle_history_imports_retained_samples_once_and_limits_distinct_products(cpm_env):
    from app.cpm import store
    from app.cpm.config import load_config
    from app.cpm.models import CpmPistonSnapshotPayload

    config = load_config()
    for day in (2, 1, 3):
        data = _sample_piston_payload(captured_at=f"2026-12-0{day}T12:00:00Z")
        cycles = data["parameters"]["cycleTimes"]
        cycles[:] = [dict(cycles[0], product=f"PART{i:02}", cycleSeconds=day) for i in range(25)]
        store.ingest_snapshot(config, CpmPistonSnapshotPayload.model_validate(data))
    with store.open_store(config) as conn:
        conn.execute("DELETE FROM cpm_cycle_history")
        conn.execute("DELETE FROM cpm_cycle_imports")
    result = store.cycle_history(config, "torna", "PART01")
    assert result == store.cycle_history(config, "torna", "PART01")
    assert len(set(result["recent"])) == 20
    assert [r["seconds"] for r in result["rows"]] == [1, 2, 3]


def test_piston_switch_requires_retained_baseline_and_applied_lifecycle(cpm_env):
    from app.cpm.config import load_config
    from app.cpm.store import open_store, turning_switch_evidence

    config = load_config()
    latest = {"company": "17", "collectorId": "lan"}
    seed = {
        "machines": [{"currentJob": {"interruptionId": "pause-A"}}],
        "productionInterruptions": [{"resumedAt": 45580, "id": "pause-A", "kind": "interruption", "process": "turning",
                                     "workOrder": "320-A", "cpmSwitchTo": "320-B", "producedQuantity": 113}],
        "productionHistory": [{"id": "history-pause-A", "sourceBatchId": "output-pause-A",
                               "workOrder": "320-A", "archivedAt": "2026-11-26T06:11:11Z"}],
    }
    with open_store(config) as conn:
        for i, at in enumerate(["08:54", "09:11"]):
            time = "2026-11-26T" + at + ":00+03:00"
            payload = {"capturedAt": time, "workOrders": [
                {"uretimNo": "320-A"}, {"uretimNo": "320-B"}, {"uretimNo": "320-C"}]}
            conn.execute("INSERT INTO cpm_snapshots VALUES (?, 'torna', '17', 'lan', 'scheduled', NULL, ?, ?, ?, ?, '{}', ?)",
                         (str(i), time, time, time, str(i), json.dumps(payload)))
        conn.execute("""INSERT INTO cpm_sync_runs
            (id,area,snapshot_id,result_world_revision,status,applied_steps_json,synced_at)
            VALUES ('proof','torna','1','2026-11-26T06:11:13Z','applied','["turning-lifecycle"]','2026-11-26T06:11:14Z')""")
    assert not turning_switch_evidence(config, seed, {**latest, "collectorId": "different"})
    proof, = turning_switch_evidence(config, seed, latest)
    assert proof["pauseId"] == "pause-A"
    assert [w["uretimNo"] for w in proof["before"]["workOrders"]] == ["320-A", "320-B"]
    assert proof["during"]["capturedAt"].startswith("2026-11-26T09:11")
    with open_store(config) as conn:
        conn.execute("UPDATE cpm_sync_runs SET status='noop'")
    assert turning_switch_evidence(config, seed, latest) == []
    with open_store(config) as conn:
        conn.execute("UPDATE cpm_sync_runs SET status='applied'")
        conn.execute("DELETE FROM cpm_snapshots WHERE id='0'")
    assert turning_switch_evidence(config, seed, latest) == []
