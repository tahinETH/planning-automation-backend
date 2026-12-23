"""Wave 3A regression tests for Çubuk Filtre (230-) CPM backend and collector parity."""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

from fastapi.testclient import TestClient
import pytest

from app.auth import create_test_session
from app.cpm import alerts
from app.cpm.config import CpmError, SUPPORTED_CPM_AREAS, validate_store_path
from app.cpm.models import CpmAreaSnapshotPayload, CpmPistonSnapshotPayload
from app.main import app
from app.production_area import area_database_path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import cpm_piston_collector as collector  # noqa: E402


def _sample_piston_payload(
    *,
    collector_id: str = "mac-vpn-collector",
    captured_at: str = "2026-11-30T11:30:00+03:00",
    trigger_kind: str = "scheduled-15m",
    request_id: str | None = None,
) -> dict:
    return {
        "schemaVersion": 1,
        "area": "torna",
        "company": "17",
        "collectorId": collector_id,
        "triggerKind": trigger_kind,
        "requestId": request_id,
        "startedAt": "2026-11-30T11:29:57+03:00",
        "capturedAt": captured_at,
        "rawMaterialScope": "141+320",
        "rawMaterials": [
            {
                "materialCode": "Z170004",
                "materialName": "[31CrMoV9V+SH+E] [Ø17,2mm]",
                "unit": "KG",
                "depot141Kg": 400.0,
                "depot320Kg": 150.0,
                "totalAvailableKg": 550.0,
                "depot250Kg": 10.0,
                "depot960Kg": 0.0,
                "otherDepots": [],
            }
        ],
        "productStocks": [
            {
                "product": "R902745121",
                "drillingQueueQty": 120.0,
                "deburringQueueQty": 0.0,
                "gkmQueueQty": 0.0,
                "gkmCompletedQty": 50.0,
                "finishedWarehouseQty": 80.0,
                "consignmentQty": 0.0,
                "scrapExcludedQty": 0.0,
                "depots": [
                    {"depotCode": "320", "depotName": "320-Piston", "version": "010", "qty": 120.0},
                    {"depotCode": "196", "depotName": "196-Göz Kontrol", "version": "", "qty": 50.0},
                    {"depotCode": "145", "depotName": "145-Ürün", "version": "", "qty": 80.0},
                ],
            }
        ],
        "workOrders": [
            {
                "uretimNo": "320-2600900",
                "product": "R902745121",
                "targetQty": 500.0,
                "orderDate": "2026-11-28",
                "orderStatus": 1,
                "currentStage": "turning-in-progress",
                "turningMachineCode": "249",
                "turningMachineName": "5-CITIZEN",
                "turningErpCode": "01-16-02-006",
                "turningProducedQty": 250.0,
                "turningLastRunAt": "2026-11-30T10:00:00+03:00",
                "stages": [
                    {
                        "isemriNo": "UIE000200001",
                        "version": "010",
                        "workCenterCode": "010",
                        "workCenterName": "CNC TORNA",
                        "targetQty": 500.0,
                        "producedQty": 250.0,
                        "scrapQty": 0.0,
                        "opStatus": 10,
                    }
                ],
            }
        ],
        "parameters": {"bomWeights": [], "cycleTimes": [], "resources": []},
    }


def _sample_filter_payload(
    *,
    collector_id: str = "mac-vpn-collector",
    captured_at: str = "2026-11-30T11:32:00+03:00",
    trigger_kind: str = "scheduled-15m",
    request_id: str | None = None,
    total_available_kg: float = 825.5,
) -> dict:
    return {
        "schemaVersion": 1,
        "area": "cubuk-filtre",
        "company": "17",
        "collectorId": collector_id,
        "triggerKind": trigger_kind,
        "requestId": request_id,
        "startedAt": "2026-11-30T11:31:55+03:00",
        "capturedAt": captured_at,
        "rawMaterialScope": "141+230",
        "rawMaterials": [
            {
                "materialCode": "Z230011",
                "materialName": "[100Cr6] [Ø8,0mm]",
                "unit": "KG",
                "depot141Kg": 500.0,
                "depot320Kg": 0.0,
                "depot230Kg": 325.5,
                "totalAvailableKg": total_available_kg,
                "depot250Kg": 42.0,
                "depot960Kg": 18.0,
                "otherDepots": [],
            }
        ],
        "productStocks": [
            {
                "product": "F.00V.C15.100",
                "formFrontQueueQty": 400.0,
                "millFrontQueueQty": 250.0,
                "filterVisualFrontQty": 180.0,
                "fasonHeatTreatmentQty": 600.0,
                "filterCompletedQty": 320.0,
                "finishedWarehouseQty": 900.0,
                "consignmentQty": 150.0,
                "scrapExcludedQty": 25.0,
                "depots": [
                    {"depotCode": "230", "depotName": "230-Çubuk Filtre", "version": "021", "qty": 400.0},
                    {"depotCode": "230", "depotName": "230-Çubuk Filtre", "version": "180", "qty": 250.0},
                    {"depotCode": "960", "depotName": "960-Fason", "version": "120", "qty": 600.0},
                    {"depotCode": "196", "depotName": "196-Göz Kontrol", "version": "101", "qty": 180.0},
                    {"depotCode": "196", "depotName": "196-Göz Kontrol", "version": "", "qty": 320.0},
                    {"depotCode": "145", "depotName": "145-Ürün", "version": "000100", "qty": 900.0},
                    {"depotCode": "800", "depotName": "800-Konsinye", "version": "000100", "qty": 150.0},
                ],
            }
        ],
        "workOrders": [
            {
                "uretimNo": "230-2601234",
                "product": "F.00V.C15.100",
                "targetQty": 1000.0,
                "orderDate": "2026-11-27",
                "orderStatus": 1,
                "currentStage": "fason-heat-treatment",
                "turningMachineCode": "111",
                "turningMachineName": "TORNOS-1",
                "turningErpCode": "01-16-01-001",
                "turningProducedQty": 1010.0,
                "turningLastRunAt": "2026-11-29T16:00:00+03:00",
                "fasonDispatchedQty": 1000.0,
                "fasonReturnedQty": 350.0,
                "stages": [
                    {
                        "isemriNo": "UIE000300001",
                        "version": "011",
                        "workCenterCode": "011",
                        "workCenterName": "TORNA",
                        "targetQty": 1000.0,
                        "producedQty": 1010.0,
                        "scrapQty": 0.0,
                        "opStatus": 20,
                    },
                    {
                        "isemriNo": "UIE000300002",
                        "version": "120",
                        "workCenterCode": "120",
                        "workCenterName": "ISIL İŞLEM-FASON",
                        "targetQty": 1000.0,
                        "producedQty": 350.0,
                        "scrapQty": 0.0,
                        "opStatus": 10,
                    },
                ],
            }
        ],
        "parameters": {
            "bomWeights": [
                {
                    "product": "F.00V.C15.100",
                    "materialCode": "Z230011",
                    "materialName": "[100Cr6] [Ø8,0mm]",
                    "grams": 14.2,
                    "unit": "GRAM",
                }
            ],
            "cycleTimes": [
                {
                    "product": "F.00V.C15.100",
                    "version": "031",
                    "workCenterCode": "031",
                    "resourceCode": "410",
                    "resourceName": "ÇAP TAŞLAMA-1",
                    "erpWorkCenterCode": "01-17-03-001",
                    "cycleSeconds": 18.5,
                }
            ],
            "resources": [
                {
                    "resourceCode": "410",
                    "resourceName": "ÇAP TAŞLAMA-1",
                    "erpWorkCenterCode": "01-17-03-001",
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


def _auth_headers(role: str = "user", area: str = "cubuk-filtre") -> dict[str, str]:
    token = create_test_session("test-password", role=role)
    return {"Authorization": f"Bearer {token}", "X-Production-Area": area}


def test_filter_snapshot_ingest_and_141_plus_230_validation(cpm_env):
    assert SUPPORTED_CPM_AREAS == frozenset({"torna", "cubuk-filtre"})
    assert CpmAreaSnapshotPayload is CpmPistonSnapshotPayload
    assert alerts._area_label("torna") == "Piston"
    assert alerts._area_label("cubuk-filtre") == "Çubuk Filtre"

    client = TestClient(app)
    collector_headers = {
        "X-CPM-Collector-Token": "test-collector-secret-token",
        "X-Production-Area": "cubuk-filtre",
    }

    # Invalid 141 + 230 sum for cubuk-filtre must fail with 422
    bad_payload = _sample_filter_payload(total_available_kg=999.0)
    bad_resp = client.post("/api/cpm/collector/ingest", json=bad_payload, headers=collector_headers)
    assert bad_resp.status_code == 422

    # Valid cubuk-filtre payload with Filter stages and Fason fields succeeds
    good_payload = _sample_filter_payload()
    ok_resp = client.post("/api/cpm/collector/ingest", json=good_payload, headers=collector_headers)
    assert ok_resp.status_code == 200
    body = ok_resp.json()
    assert body["deduplicated"] is False
    assert body["counts"]["workOrders"] == 1

    latest = client.get("/api/cpm/latest", headers=_auth_headers(area="cubuk-filtre"))
    assert latest.status_code == 200
    data = latest.json()
    assert data["status"]["supported"] is True
    assert data["status"]["area"] == "cubuk-filtre"
    snap = data["snapshot"]
    assert snap["area"] == "cubuk-filtre"
    assert snap["rawMaterialScope"] == "141+230"
    assert snap["rawMaterials"][0]["depot230Kg"] == 325.5
    assert snap["rawMaterials"][0]["totalAvailableKg"] == 825.5
    stock = snap["productStocks"][0]
    assert stock["formFrontQueueQty"] == 400.0
    assert stock["millFrontQueueQty"] == 250.0
    assert stock["filterVisualFrontQty"] == 180.0
    assert stock["fasonHeatTreatmentQty"] == 600.0
    assert stock["filterCompletedQty"] == 320.0
    wo = snap["workOrders"][0]
    assert wo["currentStage"] == "fason-heat-treatment"
    assert wo["fasonDispatchedQty"] == 1000.0
    assert wo["fasonReturnedQty"] == 350.0


def test_cross_area_isolation_with_shared_collector_id_and_db_aliasing(cpm_env):
    from app.config import settings

    # validate_store_path must reject both operational DBs (torna & cubuk-filtre)
    filter_db = area_database_path(settings.database_path, "cubuk-filtre")
    with pytest.raises(CpmError):
        validate_store_path(settings.database_path)
    with pytest.raises(CpmError):
        validate_store_path(filter_db)

    client = TestClient(app)
    token_hdr = {"X-CPM-Collector-Token": "test-collector-secret-token"}
    shared_collector = "shared-mac-collector"

    before_filter_hash = hashlib.sha256(filter_db.read_bytes()).hexdigest() if filter_db.exists() else None

    # Ingest cubuk-filtre first, then torna with the SAME collectorId
    res_filter = client.post(
        "/api/cpm/collector/ingest",
        json=_sample_filter_payload(collector_id=shared_collector),
        headers={**token_hdr, "X-Production-Area": "cubuk-filtre"},
    )
    assert res_filter.status_code == 200

    res_torna = client.post(
        "/api/cpm/collector/ingest",
        json=_sample_piston_payload(collector_id=shared_collector),
        headers={**token_hdr, "X-Production-Area": "torna"},
    )
    assert res_torna.status_code == 200

    # Reading /api/cpm/latest and /api/cpm/piston/latest per area must remain strictly isolated
    latest_filter = client.get("/api/cpm/latest", headers=_auth_headers(area="cubuk-filtre"))
    latest_filter_compat = client.get("/api/cpm/piston/latest", headers=_auth_headers(area="cubuk-filtre"))
    latest_torna = client.get("/api/cpm/latest", headers=_auth_headers(area="torna"))
    latest_torna_compat = client.get("/api/cpm/piston/latest", headers=_auth_headers(area="torna"))

    assert latest_filter.status_code == 200
    assert latest_filter.json() == latest_filter_compat.json()
    assert latest_torna.status_code == 200
    assert latest_torna.json() == latest_torna_compat.json()

    assert latest_filter.json()["snapshot"]["area"] == "cubuk-filtre"
    assert latest_filter.json()["snapshot"]["workOrders"][0]["uretimNo"] == "230-2601234"
    assert latest_torna.json()["snapshot"]["area"] == "torna"
    assert latest_torna.json()["snapshot"]["workOrders"][0]["uretimNo"] == "320-2600900"

    # Shared collectorId heartbeats remain independent per area
    hb_filter = client.post(
        "/api/cpm/collector/heartbeat",
        json={"collectorId": shared_collector, "area": "cubuk-filtre", "vpnConnected": True, "intervalSeconds": 900},
        headers={**token_hdr, "X-Production-Area": "cubuk-filtre"},
    )
    assert hb_filter.status_code == 200
    assert hb_filter.json()["pendingRequest"] is None

    # Torna has NOT heartbeated yet -> torna refresh must return 503 collector-offline, while cubuk-filtre succeeds!
    torna_req = client.post("/api/cpm/refresh-request", headers=_auth_headers("admin", area="torna"))
    assert torna_req.status_code == 503
    assert torna_req.json()["detail"]["code"] == "collector-offline"

    filter_req = client.post("/api/cpm/refresh-request", headers=_auth_headers("admin", area="cubuk-filtre"))
    assert filter_req.status_code == 200
    filter_req_id = filter_req.json()["requestId"]

    # Torna heartbeat with vpnConnected=True must NOT claim cubuk-filtre's pending request
    hb_torna = client.post(
        "/api/cpm/collector/heartbeat",
        json={"collectorId": shared_collector, "area": "torna", "vpnConnected": True, "intervalSeconds": 900},
        headers={**token_hdr, "X-Production-Area": "torna"},
    )
    assert hb_torna.status_code == 200
    assert hb_torna.json()["pendingRequest"] is None

    # cubuk-filtre heartbeat DOES claim cubuk-filtre's pending request
    hb_filter_claim = client.post(
        "/api/cpm/collector/heartbeat",
        json={"collectorId": shared_collector, "area": "cubuk-filtre", "vpnConnected": True, "intervalSeconds": 900},
        headers={**token_hdr, "X-Production-Area": "cubuk-filtre"},
    )
    assert hb_filter_claim.status_code == 200
    assert hb_filter_claim.json()["pendingRequest"]["requestId"] == filter_req_id

    # Operational Filter DB remains completely untouched
    if before_filter_hash is not None:
        assert hashlib.sha256(filter_db.read_bytes()).hexdigest() == before_filter_hash


def test_heartbeat_schema_migration_upgrades_legacy_single_column_pk(cpm_env):
    # Pre-populate legacy single-column PK cpm_collector_heartbeats table before store initialization
    cpm_env.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(cpm_env)) as legacy_conn:
        legacy_conn.executescript(
            """
            CREATE TABLE cpm_collector_heartbeats (
                collector_id TEXT PRIMARY KEY,
                area TEXT NOT NULL,
                last_seen_at TEXT NOT NULL,
                vpn_connected INTEGER NOT NULL,
                interval_seconds INTEGER NOT NULL,
                next_scheduled_at TEXT,
                last_error TEXT
            );
            INSERT INTO cpm_collector_heartbeats (
                collector_id, area, last_seen_at, vpn_connected, interval_seconds, next_scheduled_at, last_error
            ) VALUES (
                'shared-mac-collector', 'torna', '2026-11-30T10:00:00+00:00', 1, 900, NULL, NULL
            );
            """
        )

    client = TestClient(app)
    resp = client.post(
        "/api/cpm/collector/heartbeat",
        json={"collectorId": "shared-mac-collector", "area": "cubuk-filtre", "vpnConnected": True, "intervalSeconds": 900},
        headers={"X-CPM-Collector-Token": "test-collector-secret-token", "X-Production-Area": "cubuk-filtre"},
    )
    assert resp.status_code == 200

    with sqlite3.connect(str(cpm_env)) as upgraded_conn:
        cols = upgraded_conn.execute("PRAGMA table_info(cpm_collector_heartbeats)").fetchall()
        pk_map = {row[1]: row[5] for row in cols}
        assert pk_map["collector_id"] > 0
        assert pk_map["area"] > 0
        rows = upgraded_conn.execute(
            "SELECT collector_id, area FROM cpm_collector_heartbeats ORDER BY area"
        ).fetchall()
        assert rows == [("shared-mac-collector", "cubuk-filtre"), ("shared-mac-collector", "torna")]


def test_latest_endpoint_parity_when_cpm_disabled(monkeypatch, tmp_path):
    monkeypatch.delenv("CPM_ENABLED", raising=False)
    monkeypatch.setenv("CPM_STORE_PATH", str(tmp_path / "cpm.sqlite"))
    client = TestClient(app)

    for area in ("torna", "cubuk-filtre"):
        status_resp = client.get("/api/cpm/status", headers=_auth_headers(area=area))
        latest_resp = client.get("/api/cpm/latest", headers=_auth_headers(area=area))
        compat_resp = client.get("/api/cpm/piston/latest", headers=_auth_headers(area=area))
        assert status_resp.status_code == 200
        assert status_resp.json()["supported"] is True
        assert status_resp.json()["enabled"] is False
        assert latest_resp.status_code == 200
        assert compat_resp.status_code == 200
        assert latest_resp.json() == compat_resp.json()
        assert latest_resp.json()["snapshot"] is None


def test_derive_filter_wo_stage_all_key_transitions():
    def st(wc: str, *, op_status: int = 0, produced: float = 0.0, target: float = 100.0) -> dict:
        return {
            "workCenterCode": wc,
            "opStatus": op_status,
            "producedQty": produced,
            "targetQty": target,
        }

    # All 22 Filter stage centers are mapped in FILTER_STAGE_ORDER
    for code in (
        "011", "013", "010", "021", "031", "032", "180", "190",
        "020", "060", "080", "120", "130", "160", "161", "162",
        "101", "111", "290", "291", "292", "300",
    ):
        assert code in collector.FILTER_STAGE_ORDER

    assert collector._derive_filter_wo_stage([st("011"), st("120")]) == "not-started"
    assert collector._derive_filter_wo_stage([st("011", op_status=10, produced=40), st("021")]) == "turning-in-progress"
    assert collector._derive_filter_wo_stage([st("011", op_status=20, produced=100), st("021")]) == "gtm-queue"
    assert collector._derive_filter_wo_stage([st("011", op_status=20), st("021", op_status=20), st("031")]) == "diameter-grinding-queue"
    assert collector._derive_filter_wo_stage([st("031", op_status=20), st("032", produced=20)]) == "form-grinding-in-progress"
    assert collector._derive_filter_wo_stage([st("032", op_status=20), st("180")]) == "measuring-queue"
    assert collector._derive_filter_wo_stage([st("180", op_status=20), st("020")]) == "milling-queue"

    # 120 Isıl İşlem Fason wait: queued after milling OR in progress / incomplete
    assert collector._derive_filter_wo_stage([st("020", op_status=20), st("120"), st("130")]) == "fason-heat-treatment"
    assert collector._derive_filter_wo_stage([st("020", op_status=20), st("120", op_status=10, produced=0), st("130")]) == "fason-heat-treatment"
    assert collector._derive_filter_wo_stage([st("020", op_status=20), st("120", op_status=0, produced=40), st("130")]) == "fason-heat-treatment"

    # 130 Fosfat wait: queued after 120 completion OR incomplete
    assert collector._derive_filter_wo_stage([st("120", op_status=20, produced=100), st("130"), st("101")]) == "fason-phosphate"
    assert collector._derive_filter_wo_stage([st("120", op_status=20, produced=100), st("130", op_status=10, produced=25), st("101")]) == "fason-phosphate"

    # 101/111 Final Inspection & 290/291/292 Visual & 300 Completion
    assert collector._derive_filter_wo_stage([st("130", op_status=20), st("101"), st("290")]) == "final-inspection-queue"
    assert collector._derive_filter_wo_stage([st("130", op_status=20), st("111", produced=50), st("290")]) == "final-inspection-in-progress"
    assert collector._derive_filter_wo_stage([st("101", op_status=20), st("290")]) == "filter-visual-queue"
    assert collector._derive_filter_wo_stage([st("101", op_status=20), st("291", produced=50)]) == "filter-visual-in-progress"
    assert collector._derive_filter_wo_stage([st("101", op_status=20), st("290", op_status=20, produced=100)]) == "filter-completed"
    # Reviewed 2026-12-05 rule: no premature 90% completion without op_status=20 or goodQty >= targetQty
    assert collector._derive_filter_wo_stage([st("101", op_status=20), st("292", produced=95)]) == "filter-visual-in-progress"
    assert collector._derive_filter_wo_stage([st("101", op_status=20), st("292", produced=100)]) == "filter-completed"
    assert collector._derive_filter_wo_stage([st("101", op_status=20), st("292", op_status=20, produced=95)]) == "filter-completed"
    assert collector._derive_filter_wo_stage([st("290"), st("300", op_status=10, produced=10)]) == "filter-completed"


class _FakeCursor:
    def __init__(self, handler):
        self._handler = handler
        self._rows: list[tuple] = []
        self.description = [("col",)]

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, sql: str, params=None):
        self._rows = self._handler(sql, params)
        return self

    def fetchall(self):
        return list(self._rows)


class _FakeConn:
    def __init__(self):
        self.queries: list[tuple[str, object]] = []

    def cursor(self):
        return _FakeCursor(self._dispatch)

    def _dispatch(self, sql: str, params=None) -> list[tuple]:
        self.queries.append((sql, params))
        if "FROM dbo.STKKRT" in sql and "SKOD9='230'" in sql:
            assert "URETIMNO LIKE '230-%'" in sql
            return [("F.00V.C15.100",)]
        if "FROM dbo.MAMKRT" in sql:
            return [("F.00V.C15.100", "", "Z230011", "[100Cr6]", 0.0142, "KG")]
        if "FROM dbo.VW_STKDRM" in sql and "DEPKRT" in sql and "s.BIRIM" in sql:
            # Raw material rows (141 + 230 + 250 + 960 + ISK scrap excluded)
            return [
                ("Z230011", "[100Cr6]", "KG", "141", "141-Hammadde", 500.0),
                ("Z230011", "[100Cr6]", "KG", "230", "230-Çubuk Filtre", 325.5),
                ("Z230011", "[100Cr6]", "KG", "250", "250-Hcap", 40.0),
                ("Z230011", "[100Cr6]", "KG", "960", "960-Fason", 12.0),
                ("Z230011", "[100Cr6]", "KG", "ISK", "ISK-Hurda", 99.0),
                ("Z230011", "[100Cr6]", "KG", "149", "149-Hurda", 55.0),
            ]
        if "FROM dbo.VW_STKDRM" in sql:
            # Product WIP & finished stocks
            return [
                ("F.00V.C15.100", "230", "230-Çubuk Filtre", "021", 400.0),
                ("F.00V.C15.100", "230", "230-Çubuk Filtre", "180", 250.0),
                ("F.00V.C15.100", "960", "960-Fason", "120", 600.0),
                ("F.00V.C15.100", "196", "196-Göz Kontrol", "101", 180.0),
                ("F.00V.C15.100", "196", "196-Göz Kontrol", "", 320.0),
                ("F.00V.C15.100", "290", "290-Drs", "001", 40.0),
                ("F.00V.C15.100", "290", "290-Drs", "002", 12.0),
                ("F.00V.C15.100", "145H", "145H-Ürün Hazırlık", "", 15.0),
                ("F.00V.C15.100", "145", "145-Ürün", "000100", 900.0),
                ("F.00V.C15.100", "800", "800-Konsinye", "000100", 150.0),
                ("F.00V.C15.100", "149", "149-Hurda", "", 25.0),
            ]
        if "GROUP BY URETIMNO" in sql:
            assert "URETIMNO LIKE '230-%%'" in sql
            return [("230-2601234", "F.00V.C15.100", 1000.0, "2026-11-28", 1)]
        if "WITH LatestRuns AS" in sql:
            run_date = datetime(2026, 11, 29)
            run_time = datetime(1900, 1, 1, 14, 30, 0)
            return [
                (
                    "230-2601234", "UIE000300001", "011", 1000.0,
                    10, "011", "TORNA", 1010.0, 0.0, 20,
                    "111", "TORNOS-1", "01-16-01-001", run_date, run_time, "Vardiya1",
                ),
                (
                    "230-2601234", "UIE000300002", "120", 1000.0,
                    20, "120", "ISIL İŞLEM-FASON", 350.0, 0.0, 10,
                    None, "", "", None, None, None,
                ),
            ]
        if "FROM dbo.MAMKYN" in sql:
            return [("F.00V.C15.100", "031", "031", "410", "ÇAP TAŞLAMA-1", "01-17-03-001", 18.5)]
        raise AssertionError(f"Unexpected SQL in test: {sql}")


def test_collect_cubuk_filtre_snapshot_with_mock_cursor_and_http_header(cpm_env, monkeypatch):
    conn = _FakeConn()
    snap = collector.collect_cubuk_filtre_snapshot(
        conn,
        collector_id="mac-vpn-collector",
        trigger_kind="manual",
    )

    # Validates cleanly against strict Pydantic model and ingests into store
    parsed = CpmAreaSnapshotPayload.model_validate(snap)
    assert parsed.area == "cubuk-filtre"
    assert parsed.rawMaterialScope == "141+230"
    assert parsed.rawMaterials[0].depot141Kg == 500.0
    assert parsed.rawMaterials[0].depot230Kg == 325.5
    assert parsed.rawMaterials[0].totalAvailableKg == 825.5
    assert parsed.rawMaterials[0].depot250Kg == 40.0
    assert parsed.rawMaterials[0].depot960Kg == 12.0
    assert parsed.rawMaterials[0].otherDepots == []

    stk = parsed.productStocks[0]
    assert stk.formFrontQueueQty == 400.0
    assert stk.millFrontQueueQty == 250.0
    assert stk.fasonHeatTreatmentQty == 600.0
    assert stk.filterVisualFrontQty == 180.0
    assert stk.filterCompletedQty == 320.0
    assert stk.finishedWarehouseQty == 900.0
    assert stk.consignmentQty == 150.0
    assert stk.scrapExcludedQty == 25.0
    assert [(d.depotCode, d.version, d.qty) for d in stk.depots if d.depotCode in {"196", "290", "145H"}] == [
        ("196", "101", 180), ("196", "", 320), ("290", "001", 40), ("290", "002", 12), ("145H", "", 15),
    ]

    wo = parsed.workOrders[0]
    assert wo.uretimNo == "230-2601234"
    assert wo.currentStage == "fason-heat-treatment"
    assert wo.turningMachineCode == "111"
    assert wo.turningProducedQty == 1010.0
    assert wo.fasonDispatchedQty == 1000.0
    assert wo.fasonReturnedQty == 350.0

    assert parsed.parameters.bomWeights[0].grams == 14.2
    assert parsed.parameters.cycleTimes[0].cycleSeconds == 18.5

    # Verify _http_post_json sends X-Production-Area header per area
    captured_headers: list[dict[str, str]] = []

    class _FakeResp:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps({"ok": True}).encode("utf-8")

    def fake_urlopen(req, timeout=30):
        captured_headers.append(dict(req.header_items()))
        return _FakeResp()

    monkeypatch.setattr(collector, "urlopen", fake_urlopen)
    collector._http_post_json("https://example.invalid/api/cpm/collector/ingest", "tok", snap, area="cubuk-filtre")
    assert captured_headers[0]["X-production-area"] == "cubuk-filtre"

    assert collector._parse_areas("torna,cubuk-filtre") == ["torna", "cubuk-filtre"]
    assert collector._area_scoped_path("/tmp/q.json", "torna") == Path("/tmp/q.json")
    assert collector._area_scoped_path("/tmp/q.json", "cubuk-filtre") == Path("/tmp/q-cubuk-filtre.json")


def _filter_expected_basis(seed: dict) -> str:
    from app.planning_delta import state_hash

    return state_hash({**seed, "chargeJourneyNotes": [], "planningEvents": []})


def _filter_command_seed():
    prod = "F.00V.C15.100"
    filter_seed = {
        "productionArea": "cubuk-filtre",
        "schemaVersion": 22,
        "orders": [],
        "products": [
            {
                "product": prod,
                "setupFamily": "cubuk-filtre",
                "generalMachine": "L-03",
                "eligibleMachines": ["L-01", "L-02", "L-03"],
                "alternativeMachines": ["L-01", "L-02", "L-03"],
                "batchSize": 5000,
                "moq": 100,
                "diameter": "Ø4,50",
                "shiftRate": 1000,
                "dailyRate": 1000,
                "parameterDailyRate": 1000,
                "source": "01_URUNLER",
            }
        ],
        "preferences": [{"key": prod, "machines": ["L-01", "L-02", "L-03"], "ruleType": "Öncelik", "description": "", "source": "04_OPERASYON ROTASI"}],
        "restrictions": [],
        "machines": [
            {
                "id": "L-01",
                "name": "TRANSFER A",
                "active": True,
                "availableStart": 46350,
                "operationalAvailableStart": 46350,
                "planEnd": 46450,
                "note": "",
                "shiftFactor": 1,
                "capacityFactor": 1,
                "finishOffset": 0,
                "rates": {prod: 1000},
                "currentJob": {
                    "batchId": "sc-a",
                    "sharedCharge": {"id": "SC-DEMO", "quantity": 16000},
                    "workOrder": "230-2601001",
                    "product": prod,
                    "quantity": 8000,
                    "originalQuantity": 8000,
                    "remainingQuantity": 6000,
                    "start": 46348,
                    "end": 46356,
                    "dailyRate": 1000,
                    "diameter": "Ø4,50",
                },
            },
            {
                "id": "L-02",
                "name": "TRANSFER B",
                "active": True,
                "availableStart": 46350,
                "operationalAvailableStart": 46350,
                "planEnd": 46450,
                "note": "",
                "shiftFactor": 1,
                "capacityFactor": 1,
                "finishOffset": 0,
                "rates": {prod: 1000},
                "currentJob": {
                    "batchId": "sc-b",
                    "sharedCharge": {"id": "SC-DEMO", "quantity": 16000},
                    "workOrder": "230-2601001",
                    "product": prod,
                    "quantity": 8000,
                    "originalQuantity": 8000,
                    "remainingQuantity": 5000,
                    "start": 46348,
                    "end": 46355,
                    "dailyRate": 1000,
                    "diameter": "Ø4,50",
                },
            },
            {
                "id": "L-03",
                "name": "1-TOBRE OTOMAT",
                "active": True,
                "availableStart": 46350,
                "operationalAvailableStart": 46350,
                "planEnd": 46450,
                "note": "",
                "shiftFactor": 1,
                "capacityFactor": 1,
                "finishOffset": 0,
                "rates": {prod: 1000},
                "currentJob": {
                    "workOrder": "230-2601201",
                    "product": prod,
                    "quantity": 5000,
                    "originalQuantity": 5000,
                    "remainingQuantity": 4200,
                    "start": 46350,
                    "end": 46356,
                    "dailyRate": 1000,
                    "diameter": "Ø4,50",
                    "cpmProvenance": {
                        "source": "manual",
                        "manualEditedAt": "2026-11-30T11:00:00+03:00",
                    },
                },
            },
        ],
        "holidays": [],
        "calendarEvents": [],
        "savedBatches": [],
        "manualBatches": [],
        "productionHistory": [
            {
                "id": "hist-cf-1",
                "product": prod,
                "workOrder": "230-2601188",
                "machineId": "L-03",
                "machineName": "1-TOBRE OTOMAT",
                "process": "turning",
                "start": 46345,
                "completedAt": 46347,
                "plannedEnd": 46347,
                "originalQuantity": 2000,
                "completedQuantity": 2000,
                "inventoryStatus": "semi-finished",
                "archivedAt": "2026-11-23T12:00:00Z",
            }
        ],
        "wipLots": [
            {
                "id": "wip-cf-fason-1",
                "sourceHistoryEntryId": "hist-cf-1",
                "workOrder": "230-2601188",
                "product": prod,
                "family": "cubuk-filtre",
                "originalQuantity": 2000,
                "availableQuantity": 2000,
                "deliveredQuantity": 0,
                "scrappedQuantity": 0,
                "stage": "process-buffer",
                "nextProcess": "final-inspection",
                "readyAt": 46356.5,
                "completedSteps": [
                    {
                        "process": "turning",
                        "resourceId": "L-03",
                        "resourceName": "1-TOBRE OTOMAT",
                        "start": 46345,
                        "end": 46347,
                        "quantity": 2000,
                        "recordedAt": "2026-11-23T12:00:00Z",
                    },
                    {
                        "process": "milling",
                        "resourceId": "M-01",
                        "resourceName": "1-KANAL FREZE",
                        "start": 46348,
                        "end": 46350,
                        "quantity": 2000,
                        "recordedAt": "2026-11-26T12:00:00Z",
                    },
                ],
                "cpmProvenance": {
                    "source": "manual",
                    "manualEditedAt": "2026-11-27T09:00:00+03:00",
                },
                "createdAt": "2026-11-23T12:00:00Z",
                "updatedAt": "2026-11-27T09:00:00Z",
            }
        ],
        "wipMovements": [],
        "processCurrentJobs": [],
        "processOperationOverrides": [],
        "productionInterruptions": [],
        "processMasterData": {
            "version": 1,
            "resources": [
                {"id": "M-01", "sourceProgramId": "M-01", "erpWorkCenterCode": "01-12-03-005", "name": "1-KANAL FREZE", "operationCode": "M", "operationName": "FREZE", "process": "milling", "active": True, "defaultShifts": 1, "eligibleProductGroups": ["cubuk-filtre"]},
                {"id": "FI-01", "sourceProgramId": "FI-01", "erpWorkCenterCode": "01-12-24-010", "name": "1-FİNAL KONTROL", "operationCode": "FI", "operationName": "FİNAL KONTROL", "process": "final-inspection", "active": True, "defaultShifts": 1, "eligibleProductGroups": ["cubuk-filtre"]},
                {"id": "CFV-01", "sourceProgramId": "CFV-01", "erpWorkCenterCode": "01-12-16-001", "name": "Ç.F-1 TEKNOSKOP", "operationCode": "CFV", "operationName": "GÖZ KONTROL", "process": "filter-visual", "active": True, "defaultShifts": 1, "eligibleProductGroups": ["cubuk-filtre"]},
            ],
            "products": [
                {
                    "product": prod,
                    "family": "cubuk-filtre",
                    "productGroup": "cubuk-filtre",
                    "route": ["turning", "milling", "final-inspection", "filter-visual"],
                    "processes": [
                        {"process": "milling", "sequence": 10, "waitWorkdaysBefore": 0, "setupKey": prod, "resourcePriority": ["M-01"], "unitsPerShift": {"M-01": 1500}},
                        {"process": "final-inspection", "sequence": 20, "waitWorkdaysBefore": 0, "setupKey": prod, "resourcePriority": ["FI-01"], "unitsPerShift": {"FI-01": 2000}, "leadStages": [{"label": "Isıl İşlem", "days": 3, "calendarMode": "workdays"}]},
                        {"process": "filter-visual", "sequence": 30, "waitWorkdaysBefore": 0, "setupKey": prod, "resourcePriority": ["CFV-01"], "unitsPerShift": {"CFV-01": 2000}},
                    ],
                }
            ],
        },
        "setupSettings": {"model": "product-family", "shiftHours": 8, "sameDiameterHours": 1, "differentDiameterHours": 3, "sameFamilyDifferentDiameterHours": 2, "crossFamilyHours": 5},
    }

    return filter_seed


def test_wave3_filter_production_commands_turning_and_fason_wip(cpm_env, monkeypatch, tmp_path):
    from app import database as db
    from app.config import settings
    from app.production_area import production_area

    monkeypatch.setenv("CPM_PILOT_MODE", "unrestricted")
    monkeypatch.setitem(settings.__dict__, "database_path", tmp_path / "planning.sqlite")
    monkeypatch.setitem(settings.__dict__, "upload_dir", tmp_path / "uploads")

    filter_seed = _filter_command_seed()
    prod = filter_seed["products"][0]["product"]

    with TestClient(app) as client:
        db.set_app_user_area_role("operator@example.com", "cubuk-filtre")
        hdr_filter = {
            "Authorization": f"Bearer {create_test_session(settings.admin_password, role='operator')}",
            "X-Production-Area": "cubuk-filtre",
        }
        tok = production_area.set("cubuk-filtre")
        try:
            db.init_database()
            saved_world = db.save_planning_state(
                filter_seed,
                can_manage_settings=True,
                flow_settings_version=1,
                route_placement_version=1,
                production_split_version=1,
                process_wait_settings_version=1,
                stock_planning_version=1,
                monthly_planning_version=1,
            )
        finally:
            production_area.reset(tok)

        # 1. Execute syncCpmTurningProgress in cubuk-filtre
        saved_seed = saved_world["seed"]
        trn_payload = {
            "requestId": "w3-cf-trn-1",
            "expectedBasis": _filter_expected_basis(saved_seed),
            "command": {
                "kind": "syncCpmTurningProgress",
                "args": [
                    [
                        {
                            "machineId": "L-03",
                            "machineName": "1-TOBRE OTOMAT",
                            "product": prod,
                            "workOrder": "230-2601201",
                            "assignedQty": 5000,
                            "currentRemaining": 4200,
                            "nextRemaining": 3200,
                            "cpmProducedQty": 1800,
                            "cpmCapturedAt": "2026-11-30T15:00:00+03:00",
                            "nextProvenance": {
                                "source": "cpm-auto",
                                "cpmCapturedAt": "2026-11-30T15:00:00+03:00",
                                "cpmValue": 3200,
                                "previousManualEntry": {
                                    "value": 4200,
                                    "enteredAt": "2026-11-30T11:00:00+03:00",
                                    "supersededAt": "2026-11-30T15:00:00+03:00",
                                },
                            },
                        }
                    ]
                ],
            },
        }
        trn_resp = client.post("/api/production/commands", headers=hdr_filter, json=trn_payload)
        assert trn_resp.status_code == 200, trn_resp.text
        after_trn = client.get("/api/planning-state", headers=hdr_filter).json()["seed"]
        l01 = next(m for m in after_trn["machines"] if m["id"] == "L-01")
        l02 = next(m for m in after_trn["machines"] if m["id"] == "L-02")
        l03 = next(m for m in after_trn["machines"] if m["id"] == "L-03")
        assert l03["currentJob"]["remainingQuantity"] == 3200
        assert l03["currentJob"]["cpmProvenance"]["previousManualEntry"]["value"] == 4200
        # Shared charge portions L-01 / L-02 stay completely intact
        assert l01["currentJob"]["remainingQuantity"] == 6000
        assert l02["currentJob"]["remainingQuantity"] == 5000

        # 2. Execute syncCpmWipLots releasing Fason buffer + final-inspection (4 scrap) + filter-visual
        filter_snapshot = {
            "schemaVersion": 1,
            "area": "cubuk-filtre",
            "company": "17",
            "collectorId": "test-collector",
            "triggerKind": "scheduled-15m",
            "startedAt": "2026-11-30T14:59:55+03:00",
            "capturedAt": "2026-11-30T15:00:00+03:00",
            "rawMaterialScope": "141+230",
            "rawMaterials": [],
            "productStocks": [],
            "workOrders": [
                {
                    "uretimNo": "230-2601188",
                    "product": prod,
                    "targetQty": 2000,
                    "orderDate": "2026-11-23",
                    "orderStatus": 2,
                    "currentStage": "filter-completed",
                    "turningMachineCode": "113",
                    "turningMachineName": "1-TOBRE OTOMAT",
                    "turningErpCode": "01-12-02-004",
                    "turningProducedQty": 2000,
                    "turningLastRunAt": "2026-11-23T12:00:00+03:00",
                    "fasonDispatchedQty": 2000,
                    "fasonReturnedQty": 2000,
                    "stages": [
                        {"isemriNo": "IE-120", "version": "120", "workCenterCode": "120", "workCenterName": "ISIL İŞLEM-FASON", "targetQty": 2000, "producedQty": 2000, "scrapQty": 0, "opStatus": 20, "lastRunAt": "2026-11-28T10:00:00+03:00"},
                        {"isemriNo": "IE-101", "version": "101", "workCenterCode": "101", "workCenterName": "FİNAL KONTROL", "targetQty": 2000, "producedQty": 1996, "scrapQty": 4, "opStatus": 20, "lastErpCode": "01-12-24-010", "lastMachineName": "1-FİNAL KONTROL", "lastRunAt": "2026-11-29T12:00:00+03:00"},
                        {"isemriNo": "IE-290", "version": "290", "workCenterCode": "290", "workCenterName": "GÖZ KONTROL", "targetQty": 1996, "producedQty": 1996, "scrapQty": 0, "opStatus": 20, "lastErpCode": "01-12-16-001", "lastMachineName": "Ç.F-1 TEKNOSKOP ", "lastRunAt": "2026-11-30T11:00:00+03:00"},
                    ],
                }
            ],
            "parameters": {"bomWeights": [], "cycleTimes": [], "resources": []},
        }
        wip_payload = {
            "requestId": "w3-cf-wip-1",
            "expectedBasis": _filter_expected_basis(after_trn),
            "command": {
                "kind": "syncCpmWipLots",
                "args": [filter_snapshot, [{"lotId": "wip-cf-fason-1", "applyScrap": True}]],
            },
        }
        wip_resp = client.post("/api/production/commands", headers=hdr_filter, json=wip_payload)
        assert wip_resp.status_code == 200, wip_resp.text
        after_wip = client.get("/api/planning-state", headers=hdr_filter).json()["seed"]
        ready_lots = [l for l in after_wip["wipLots"] if l["stage"] == "delivery-ready"]
        scrap_lots = [l for l in after_wip["wipLots"] if l["stage"] == "scrapped"]
        assert len(ready_lots) == 1
        assert len(scrap_lots) == 1
        assert ready_lots[0]["availableQuantity"] == 1996
        assert scrap_lots[0]["scrappedQuantity"] == 4
        assert ready_lots[0]["cpmProvenance"]["source"] == "cpm-auto"
        movement_kinds = {m["kind"] for m in after_wip.get("wipMovements", [])}
        assert "buffer-released" in movement_kinds
        assert "process-completed" in movement_kinds
        assert "scrapped" in movement_kinds

        # 3. Execute syncCpmSharedChargeCompletions for L-01 + L-02 (230-2601001, 16,000) -> consolidates archive/WIP & stores cpmVariance
        shared_seed = json.loads(json.dumps(after_wip))
        by_id_sc = {m["id"]: m for m in shared_seed["machines"]}
        by_id_sc["L-01"]["currentJob"] = {
            "batchId": "sc-cmd-1",
            "sharedCharge": {"id": "SC-CMD-1", "quantity": 16000},
            "workOrder": "230-2601001",
            "product": prod,
            "quantity": 8000,
            "originalQuantity": 8000,
            "remainingQuantity": 6000,
            "start": 46348,
            "end": 46352,
            "dailyRate": 1000,
            "diameter": "Ø4,50",
        }
        by_id_sc["L-02"]["currentJob"] = {
            "batchId": "sc-cmd-2",
            "sharedCharge": {"id": "SC-CMD-1", "quantity": 16000},
            "workOrder": "230-2601001",
            "product": prod,
            "quantity": 8000,
            "originalQuantity": 8000,
            "remainingQuantity": 5000,
            "start": 46348,
            "end": 46352,
            "dailyRate": 1000,
            "diameter": "Ø4,50",
        }
        tok2 = production_area.set("cubuk-filtre")
        try:
            saved_sc = db.save_planning_state(
                shared_seed,
                can_manage_settings=True,
                flow_settings_version=1,
                route_placement_version=1,
                production_split_version=1,
                process_wait_settings_version=1,
                stock_planning_version=1,
                monthly_planning_version=1,
            )
        finally:
            production_area.reset(tok2)

        sc_payload = {
            "requestId": "w3-cf-shared-1",
            "expectedBasis": _filter_expected_basis(saved_sc["seed"]),
            "command": {
                "kind": "syncCpmSharedChargeCompletions",
                "args": [
                    [
                        {
                            "sharedChargeId": "SC-CMD-1",
                            "workOrder": "230-2601001",
                            "product": prod,
                            "machineIds": ["L-01", "L-02"],
                            "machineNames": ["TRANSFER 1", "TRANSFER 2"],
                            "plannedTotalQty": 16000,
                            "priorArchivedQty": 0,
                            "cpmActualTotalQty": 16000,
                            "cpmScrapQty": 0,
                            "completedAtSerial": 46353,
                            "cpmStage": "gtm-queue",
                            "cpmCapturedAt": "2026-11-30T15:00:00+03:00",
                            "cpmLastRunAt": "2026-11-30T14:00:00+03:00",
                            "channels": [
                                {
                                    "machineId": "L-01",
                                    "machineName": "TRANSFER 1",
                                    "plannedQty": 8000,
                                    "appRemainingBeforeSync": 6000,
                                    "appProducedBeforeSync": 2000,
                                    "cpmActualQty": 11000,
                                    "cpmScrapQty": 0,
                                    "plannedStart": 46348,
                                    "plannedEnd": 46352,
                                    "cpmLastRunAt": "2026-11-30T14:00:00+03:00",
                                },
                                {
                                    "machineId": "L-02",
                                    "machineName": "TRANSFER 2",
                                    "plannedQty": 8000,
                                    "appRemainingBeforeSync": 5000,
                                    "appProducedBeforeSync": 3000,
                                    "cpmActualQty": 5000,
                                    "cpmScrapQty": 0,
                                    "plannedStart": 46348,
                                    "plannedEnd": 46352,
                                    "cpmLastRunAt": "2026-11-30T14:00:00+03:00",
                                },
                            ],
                        }
                    ]
                ],
            },
        }
        sc_resp = client.post("/api/production/commands", headers=hdr_filter, json=sc_payload)
        assert sc_resp.status_code == 200, sc_resp.text
        sc_replay = client.post("/api/production/commands", headers=hdr_filter, json=sc_payload)
        assert sc_replay.status_code == 200 and sc_replay.json().get("replayed") is True
        after_sc = client.get("/api/planning-state", headers=hdr_filter).json()["seed"]
        sc_by_id = {m["id"]: m for m in after_sc["machines"]}
        assert sc_by_id["L-01"]["currentJob"]["product"] == ""
        assert sc_by_id["L-02"]["currentJob"]["product"] == ""
        sc_lots = [l for l in after_sc["wipLots"] if l["workOrder"] == "230-2601001"]
        assert len(sc_lots) == 1 and sc_lots[0]["availableQuantity"] == 16000
        variance_events = [e for e in after_sc.get("planningEvents", []) if e.get("cpmVariance")]
        assert len(variance_events) == 1
        assert variance_events[0]["cpmVariance"]["unloggedAppDelta"] == 11000
        assert variance_events[0]["cpmVariance"]["channels"][0]["cpmActualQty"] == 11000


def test_collect_urtrko_per_machine_turning_outputs_and_fallback():
    class _MachineOutConn:
        def __init__(self):
            self._rows = []
            self.description = [("col",)]

        def cursor(self):
            return self

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def execute(self, sql, params=None):
            if "INFORMATION_SCHEMA.COLUMNS" in sql:
                self._rows = [("URETIMNO",), ("KAYNAKKOD",), ("ISMERKEZKOD",), ("MIKTAR",), ("FIREMIKTAR",), ("BITTARIH",), ("BITTARIHSAAT",)]
            elif "GROUP BY o.URETIMNO" in sql:
                self._rows = [
                    ("230-SHARED-1", "L-01", "TRANSFER 1", "010", 11000.0, 0.0, 2, None, None),
                    ("230-SHARED-1", "L-02", "TRANSFER 2", "010", 5000.0, 0.0, 1, None, None),
                ]
            else:
                self._rows = []

        def fetchall(self):
            return self._rows

    res = collector._query_urtrko_turning_machine_outputs(_MachineOutConn(), ["230-SHARED-1"], ("010", "011", "013"))
    assert len(res["230-SHARED-1"]) == 2
    assert res["230-SHARED-1"][0]["machineCode"] == "L-01"
    assert res["230-SHARED-1"][0]["producedQty"] == 11000.0
    assert res["230-SHARED-1"][1]["producedQty"] == 5000.0

    # Validates against strict CpmWorkOrderMachineOutput Pydantic schema
    from app.cpm.models import CpmWorkOrderMachineOutput
    for item in res["230-SHARED-1"]:
        CpmWorkOrderMachineOutput.model_validate(item)

    class _FailingConn:
        def cursor(self):
            raise RuntimeError("transient query failure")

    assert collector._query_urtrko_turning_machine_outputs(_FailingConn(), ["230-SHARED-1"], ("010",)) == {}


def test_filter_binding_commits_each_portion_once_or_none(cpm_env, monkeypatch, tmp_path):
    from datetime import timezone
    from app import database as db
    from app.config import settings
    from app.production_area import production_area

    monkeypatch.setenv("CPM_PILOT_MODE", "phase-1")
    monkeypatch.setenv("CPM_SERVER_AUTO_SYNC", "false")
    monkeypatch.setitem(settings.__dict__, "database_path", tmp_path / "planning.sqlite")
    monkeypatch.setitem(settings.__dict__, "upload_dir", tmp_path / "uploads")
    seed = _filter_command_seed()
    seed["planNeedsRecalculation"] = True
    seed["manualBatches"] = [
        dict(id=f"portion-{i}", machineId=f"L-0{i}", product=seed["products"][0]["product"],
             workOrder="ID-test", sharedCharge=dict(id="test", quantity=1000), locked=True,
             quantity=qty, start=46360, end=46361, planColumn=i, sequence=1, status="planned")
        for i, qty in enumerate([600, 400], 1)
    ]
    with TestClient(app) as client:
        db.set_app_user_area_role("operator@example.com", "cubuk-filtre")
        headers = _auth_headers("operator")
        token = production_area.set("cubuk-filtre")
        try:
            db.init_database()
            saved = db.save_planning_state(seed, can_manage_settings=True, flow_settings_version=1,
                route_placement_version=1, production_split_version=1, process_wait_settings_version=1,
                stock_planning_version=1, monthly_planning_version=1)
            capture = datetime.now(timezone.utc).isoformat()
            payload = _sample_filter_payload(captured_at=capture)
            payload["startedAt"] = capture
            order = payload["workOrders"][0]
            order.update(currentStage="not-started", turningProducedQty=0, turningLastRunAt=None,
                         fasonDispatchedQty=0, fasonReturnedQty=0, stages=[])
            upload = client.post("/api/cpm/collector/ingest", json=payload, headers={
                "X-CPM-Collector-Token": "test-collector-secret-token", "X-Production-Area": "cubuk-filtre"})
            assert upload.status_code == 200, upload.text
            reading = client.get("/api/cpm/latest", headers=headers).json()
            pair = {"batchId": "portion-1", "order": order["uretimNo"]}
            intent = {"snapshotId": reading["snapshot"]["snapshotId"], "bindings": [pair]}
            request = {"requestId": "cf-bind-test", "expectedBasis": _filter_expected_basis(saved["seed"]),
                       "command": {"kind": "bindFilterOrders", "args": [intent]}}
            route = "/api/production/commands"
            assert client.post(route, headers=_auth_headers("viewer"), json=request).status_code == 403
            assert client.post(route, headers=_auth_headers("admin", "torna"), json=request).status_code == 422
            monkeypatch.setenv("CPM_PILOT_MODE", "strict")
            assert client.post(route, headers=headers, json=request).status_code == 422
            monkeypatch.setenv("CPM_PILOT_MODE", "phase-1")
            assert client.post(route, headers=headers, json={**request, "expectedBasis": "0"*64}).status_code == 409
            for invalid in [{**intent, "snapshotId": "old"}, {**intent, "bindings": [pair, pair]},
                            {**intent, "bindings": [{**pair, "order": "230-999"}]}]:
                bad = {**request, "command": {"kind": "bindFilterOrders", "args": [invalid]}}
                assert client.post(route, headers=headers, json=bad).status_code == 422
                assert db.planning_state()["updatedAt"] == saved["updatedAt"]
            response = client.post(route, headers=headers, json=request)
            assert response.status_code == 200, response.text
            reloaded = db.planning_state()
            assert reloaded["seed"]["manualBatches"] == [
                {**b, "workOrder": order["uretimNo"]} for b in saved["seed"]["manualBatches"]]
            assert reloaded["seed"]["planNeedsRecalculation"] is True
            assert reloaded["seed"]["planningEvents"][0]["type"] == "work-order"
            assert client.post(route, headers=headers, json=request).json()["replayed"] is True
            assert db.planning_state()["updatedAt"] == reloaded["updatedAt"]
        finally:
            production_area.reset(token)


def test_filter_material_sync_on_ingest_without_browser(cpm_env, monkeypatch, tmp_path):
    from app import database as db
    from app.config import settings
    from app.production_area import production_area

    monkeypatch.delenv("CPM_PILOT_MODE", raising=False)
    monkeypatch.setitem(settings.__dict__, "database_path", tmp_path / "planning.sqlite")
    monkeypatch.setitem(settings.__dict__, "upload_dir", tmp_path / "uploads")
    db.init_database()
    seed = json.loads((Path(__file__).parent / "fixtures/filter-meeting.json").read_text())["seed"]
    seed["planNeedsRecalculation"] = True
    seed["rawMaterialSettings"] = {
        "stockDate": "2026-11-02", "scrapPercent": 2,
        "stocks": [{"materialCode": "Z130003", "kg": 100}, {"materialCode": "Z130004", "kg": 25}],
    }
    token = production_area.set("cubuk-filtre")
    try:
        db.init_database()
        opening = db.save_planning_state(
            seed, can_manage_settings=True, flow_settings_version=1, route_placement_version=1,
            production_split_version=1, process_wait_settings_version=1, stock_planning_version=1,
            monthly_planning_version=1,
        )
    finally:
        production_area.reset(token)

    client = TestClient(app)
    headers = {"X-CPM-Collector-Token": "test-collector-secret-token", "X-Production-Area": "cubuk-filtre"}
    payload = _sample_filter_payload()
    payload["rawMaterials"][0]["materialCode"] = "Z130003"
    payload["productStocks"] = []
    payload["workOrders"] = []

    def ingest(reading):
        response = client.post("/api/cpm/collector/ingest", headers=headers, json=reading)
        assert response.status_code == 200, response.text
        return response.json()["autoSync"]

    applied = ingest(payload)
    assert applied["status"] == "applied", applied
    assert applied["appliedSteps"] == ["raw-materials"]
    assert applied["worldRevision"] != opening["updatedAt"]
    current = client.get("/api/planning-state", headers=_auth_headers(role="admin")).json()
    saved = current["seed"]
    assert current["updatedAt"] == applied["worldRevision"]
    assert saved["planNeedsRecalculation"] is True
    for key in ("manualBatches", "machines", "wipLots", "orders"):
        assert saved.get(key) == opening["seed"].get(key)
    material = saved["rawMaterialSettings"]
    assert material["stockDate"] == "2026-11-30"
    assert material["scrapPercent"] == 2
    rows = {row["materialCode"]: row for row in material["stocks"]}
    assert rows["Z130003"]["kg"] == 825.5
    assert rows["Z130003"]["provenance"]["previousManualEntry"]["value"] == 100
    assert rows["Z130004"]["kg"] == 25
    assert ingest(payload)["worldRevision"] == current["updatedAt"]
    older = _sample_filter_payload(captured_at="2026-11-30T11:31:59+03:00")
    older["rawMaterials"][0]["materialCode"] = "Z130002"
    assert ingest(older)["worldRevision"] == current["updatedAt"]
    assert client.get("/api/planning-state", headers=_auth_headers(role="admin")).json()["seed"] == saved


@pytest.mark.parametrize("field,value", [("unit", "ADET"), ("rawMaterialScope", "141+320")])
def test_filter_material_rejects_incompatible_units_and_depots(cpm_env, field, value):
    payload = _sample_filter_payload()
    target = payload if field == "rawMaterialScope" else payload["rawMaterials"][0]
    target[field] = value
    response = TestClient(app).post("/api/cpm/collector/ingest", json=payload, headers={
        "X-CPM-Collector-Token": "test-collector-secret-token", "X-Production-Area": "cubuk-filtre",
    })
    assert response.status_code == 422


def test_filter_material_command_is_scoped_to_its_own_area(monkeypatch):
    from app.cpm.config import validate_cpm_pilot_command

    monkeypatch.delenv("CPM_PILOT_MODE", raising=False)
    command = {"kind": "syncCpmRawMaterials", "args": [_sample_filter_payload()]}
    validate_cpm_pilot_command("cubuk-filtre", command)
    with pytest.raises(ValueError, match="141"):
        validate_cpm_pilot_command("cubuk-filtre", {**command, "args": [_sample_piston_payload()]})
    monkeypatch.setenv("CPM_PILOT_MODE", "strict")
    with pytest.raises(ValueError, match="Çubuk Filtre"):
        validate_cpm_pilot_command("cubuk-filtre", command)
