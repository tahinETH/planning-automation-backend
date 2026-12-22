"""Batch 6 regression tests for Piston CPM collector extensions (MAMROT, URTRKD, PZTVRL, PZTSOH)."""
from __future__ import annotations

from datetime import date, datetime

from fastapi.testclient import TestClient
import pytest

from app.auth import create_test_session
from app.cpm.models import CpmPistonSnapshotPayload
from app.main import app
from scripts import cpm_piston_collector as collector


@pytest.fixture(autouse=True)
def initialized_planning_db():
    from app import database

    database.init_database()


@pytest.fixture
def cpm_env(monkeypatch, tmp_path):
    store_file = tmp_path / "cpm-source" / "piston_snapshots.sqlite"
    monkeypatch.setenv("CPM_ENABLED", "true")
    monkeypatch.setenv("CPM_COLLECTOR_TOKEN", "batch6-collector-token")
    monkeypatch.setenv("CPM_REFRESH_INTERVAL_SECONDS", "900")
    monkeypatch.setenv("CPM_STORE_PATH", str(store_file))
    return store_file


def _auth_headers(role: str = "admin", area: str = "torna") -> dict[str, str]:
    token = create_test_session("test-password", role=role)
    return {"Authorization": f"Bearer {token}", "X-Production-Area": area}


def test_collect_piston_snapshot_normalizes_batch6_tables_and_ingests(cpm_env, monkeypatch):
    def fake_query(_conn, sql: str, params=None):
        if "SELECT DISTINCT MALKOD FROM (" in sql:
            return [("R902745121",)]
        if "FROM dbo.MAMKRT" in sql:
            return [("R902745121", "010", "Z170004", "31CrMoV9V 17,2mm", 74.45, "GRAM")]
        if "FROM dbo.VW_STKDRM" in sql and "s.BIRIM" in sql:
            return [("Z170004", "31CrMoV9V 17,2mm", "KG", "141", "141-Hammadde", 1200.0)]
        if "FROM dbo.VW_STKDRM" in sql:
            return [("R902745121", "320", "320-Piston", "010", 500.0)]
        if "GROUP BY URETIMNO" in sql:
            return [("320-2601111", "R902745121", 1000.0, "2026-12-01", 1)]
        if "WITH LatestRuns AS" in sql:
            return [
                (
                    "320-2601111",
                    "UIE001",
                    "010",
                    1000.0,
                    10,
                    "010",
                    "CNC TORNA",
                    400.0,
                    0.0,
                    10,
                    "249",
                    "5-CITIZEN (Cincom)",
                    "01-16-02-006",
                    datetime(2026, 12, 8),
                    datetime(1900, 1, 1, 14, 30, 0),
                    "Vardiya1",
                    10.0,
                )
            ]
        if "FROM dbo.MAMKYN" in sql:
            return [("R902745121", "010", "010", "249", "5-CITIZEN (Cincom)", "01-16-02-006", 42.0)]
        if "FROM dbo.MAMROT" in sql:
            return [
                ("R902745121", "010", 10, "010", "CNC TORNA", 1),
                ("R902745121", "010", 10, "010", "CNC TORNA DUPLICATE", 1),
                ("R902745121", "040", 20, "040", "DELME", 1),
                ("R902745121", "060", 30, "060", "ÇAPAK ALMA", 1),
                ("R902745121", "160", 40, "160", "YIKAMA", 1),
                ("R902745121", "", 50, "290", "GÖZ KONTROL", 0),
                # Non-Piston operation code must be excluded
                ("R902745121", "120", 60, "120", "ISIL İŞLEM-FASON", 1),
            ]
        if "FROM dbo.URTRKD" in sql:
            return [
                (
                    9001,
                    "249",
                    "5-CITIZEN (Cincom)",
                    "01-16-02-006",
                    "ARZ01",
                    "Mekanik Arıza",
                    datetime(2026, 12, 8),
                    datetime(1900, 1, 1, 9, 15, 0),
                    datetime(2026, 12, 8),
                    datetime(1900, 1, 1, 11, 45, 0),
                    0.0,  # derive 150 minutes from endedAt - startedAt
                    "Vardiya1",
                    "320-2601111",
                ),
                (
                    9002,
                    "358",
                    "TBT SL250-4 SELSA",
                    "01-16-09-003",
                    "BKM02",
                    "Planlı Bakım",
                    datetime(2026, 12, 9),
                    datetime(1900, 1, 1, 8, 0, 0),
                    None,
                    None,
                    45.0,
                    "Vardiya1",
                    None,
                ),
                # Duplicate ID keeps latest occurrence cleanly
                (
                    9001,
                    "249",
                    "5-CITIZEN (Cincom)",
                    "01-16-02-006",
                    "ARZ01",
                    "Mekanik Arıza",
                    datetime(2026, 12, 8),
                    datetime(1900, 1, 1, 9, 15, 0),
                    datetime(2026, 12, 8),
                    datetime(1900, 1, 1, 11, 45, 0),
                    0.0,
                    "Vardiya1",
                    "320-2601111",
                ),
            ]
        if "FROM dbo.PZTVRL" in sql:
            return [
                ("249", "5-CITIZEN (Cincom)", 2026, 50, 2),
                ("358", "TBT SL250-4 SELSA", 2026, 50, 5),  # clamp -> 3
                ("359", "TBT SL200-2", 2026, 51, -2),  # clamp -> 0
            ]
        if "FROM dbo.PZTSOH" in sql:
            return [
                ("REL-01", "SIP-100", "R902745121", date(2026, 12, 18), 1500.0, date(2026, 12, 8), "Bosch Bursa"),
                ("REL-01", "SIP-100", "R902745121", date(2026, 12, 18), 500.0, date(2026, 12, 8), "Bosch Bursa"),
                ("REL-02", "", "R902745121", "2026-12-25", 800.0, "2026-12-09"),
                ("REL-ZERO", "SIP-999", "R902745121", "2026-12-20", 0.0, "2026-12-09"),
            ]
        return []

    monkeypatch.setattr(collector, "_query", fake_query)
    snapshot = collector.collect_piston_snapshot(
        None,
        collector_id="batch6-test-collector",
        trigger_kind="manual",
    )

    # Strict Pydantic schema validation
    parsed = CpmPistonSnapshotPayload.model_validate(snapshot)

    # 1. MAMROT routeSteps: only 010, 040, 060, 160, 290 and deduplicated
    route_steps = parsed.parameters.routeSteps
    assert [step.workCenterCode for step in route_steps] == ["010", "040", "060", "160", "290"]
    assert route_steps[0].opNo == 10
    assert route_steps[0].active is True
    assert route_steps[-1].active is False

    # 2. URTRKD machineStoppages: ISO +03:00, deduplicated, open + derived duration
    stoppages = parsed.machineStoppages
    assert len(stoppages) == 2
    assert stoppages[0].id == "9002"
    assert stoppages[0].startedAt == "2026-12-09T08:00:00+03:00"
    assert stoppages[0].endedAt is None
    assert stoppages[0].durationMinutes == 45.0
    assert stoppages[1].id == "9001"
    assert stoppages[1].startedAt == "2026-12-08T09:15:00+03:00"
    assert stoppages[1].endedAt == "2026-12-08T11:45:00+03:00"
    assert stoppages[1].durationMinutes == 150.0
    assert stoppages[1].uretimNo == "320-2601111"

    # 3. PZTVRL shiftRoster: Monday ISO weekStart + shiftCount clamped 0..3
    roster = parsed.shiftRoster
    assert [(r.machineCode, r.weekStart, r.shiftCount) for r in roster] == [
        ("249", "2026-12-07", 2),
        ("358", "2026-12-07", 3),
        ("359", "2026-12-14", 0),
    ]
    assert roster[0].note == "2026-W50"

    # 4. PZTSOH callOffReleases: aggregated by (doc, product, dueDate), zero qty excluded
    releases = parsed.callOffReleases
    assert len(releases) == 2
    assert releases[0].documentNo == "SIP-100-REL-01"
    assert releases[0].dueDate == "2026-12-18"
    assert releases[0].quantity == 2000.0
    assert releases[0].customerName == "Bosch Bursa"
    assert releases[1].documentNo == "REL-02"
    assert releases[1].dueDate == "2026-12-25"
    assert releases[1].quantity == 800.0

    # Round-trip ingest & latest read via FastAPI
    client = TestClient(app)
    ingest = client.post(
        "/api/cpm/collector/ingest",
        json=snapshot,
        headers={"X-CPM-Collector-Token": "batch6-collector-token"},
    )
    assert ingest.status_code == 200, ingest.text
    counts = ingest.json()["counts"]
    assert counts["routeSteps"] == 5
    assert counts["machineStoppages"] == 2
    assert counts["shiftRoster"] == 3
    assert counts["callOffReleases"] == 2

    latest = client.get("/api/cpm/latest", headers=_auth_headers())
    assert latest.status_code == 200
    loaded = latest.json()["snapshot"]
    assert len(loaded["parameters"]["routeSteps"]) == 5
    assert len(loaded["machineStoppages"]) == 2
    assert len(loaded["shiftRoster"]) == 3
    assert len(loaded["callOffReleases"]) == 2
    # Legacy snapshots must keep their original field set for replay deduplication.
    assert "warehouse145hStatus" not in loaded["workOrders"][0]
    assert "operationScrapQty" not in loaded["workOrders"][0]["stages"][0]


def test_collect_piston_snapshot_empty_and_bounded_safety(monkeypatch):
    # Legacy mock returning [] for unknown tables produces clean empty lists
    def empty_query(_conn, sql: str, params=None):
        if "SELECT DISTINCT MALKOD FROM (" in sql:
            return [("R902745121",)]
        return []

    monkeypatch.setattr(collector, "_query", empty_query)
    snap = collector.collect_piston_snapshot(None, collector_id="legacy-mock", trigger_kind="manual")
    parsed = CpmPistonSnapshotPayload.model_validate(snap)
    assert parsed.parameters.routeSteps == []
    assert parsed.machineStoppages == []
    assert parsed.shiftRoster == []
    assert parsed.callOffReleases == []

    # Oversized URTRKD result is strictly bounded to 500 items
    def oversized_stoppages_query(_conn, sql: str, params=None):
        if "SELECT DISTINCT MALKOD FROM (" in sql:
            return [("R902745121",)]
        if "FROM dbo.URTRKD" in sql:
            return [
                (
                    idx,
                    "249",
                    "5-CITIZEN (Cincom)",
                    "01-16-02-006",
                    "ARZ01",
                    "Arıza",
                    datetime(2026, 12, 8),
                    datetime(1900, 1, 1, 8, idx % 60, 0),
                    None,
                    None,
                    15.0,
                    "Vardiya1",
                    None,
                )
                for idx in range(620)
            ]
        if "FROM dbo.PZTVRL" in sql:
            raise RuntimeError("Simulated PZTVRL permission error")
        return []

    monkeypatch.setattr(collector, "_query", oversized_stoppages_query)
    bounded = collector.collect_piston_snapshot(None, collector_id="bounded-mock", trigger_kind="manual")
    parsed_bounded = CpmPistonSnapshotPayload.model_validate(bounded)
    assert len(parsed_bounded.machineStoppages) == 500
    # Failed PZTVRL query degrades gracefully to empty list
    assert parsed_bounded.shiftRoster == []


def test_collect_cubuk_filtre_snapshot_skips_piston_only_batch6_tables(monkeypatch):
    def filter_query(_conn, sql: str, params=None):
        for forbidden in ("dbo.MAMROT", "dbo.URTRKD", "dbo.PZTVRL", "dbo.PZTSOH"):
            assert forbidden not in sql, f"Çubuk Filtre should not query {forbidden}"
        if "SELECT DISTINCT MALKOD FROM (" in sql:
            return [("F.00V.C15.100",)]
        return []

    monkeypatch.setattr(collector, "_query", filter_query)
    snap = collector.collect_cubuk_filtre_snapshot(None, collector_id="filter-check", trigger_kind="manual")
    parsed = CpmPistonSnapshotPayload.model_validate(snap)
    assert parsed.area == "cubuk-filtre"
    assert parsed.parameters.routeSteps == []
    assert parsed.machineStoppages == []
    assert parsed.shiftRoster == []
    assert parsed.callOffReleases == []


def test_collect_piston_snapshot_excludes_non_piston_stoppages(monkeypatch):
    seen_stoppage_sql: list[str] = []

    def filtered_query(_conn, sql: str, params=None):
        if "SELECT DISTINCT MALKOD FROM (" in sql:
            return [("R902745121",)]
        if "FROM dbo.URTRKD" in sql:
            seen_stoppage_sql.append(sql)
            return [
                # Valid Piston stoppage with 320- WO
                (
                    9101,
                    "249",
                    "5-CITIZEN (Cincom)",
                    "01-16-02-006",
                    "ARZ01",
                    "Mekanik Arıza",
                    datetime(2026, 12, 9),
                    datetime(1900, 1, 1, 9, 0, 0),
                    None,
                    None,
                    30.0,
                    "Vardiya1",
                    "320-2601111",
                ),
                # Valid Piston stoppage without WO (setup / planned maintenance)
                (
                    9102,
                    "358",
                    "TBT SL250-4 SELSA",
                    "01-16-09-003",
                    "BKM02",
                    "Planlı Bakım",
                    datetime(2026, 12, 9),
                    datetime(1900, 1, 1, 10, 0, 0),
                    None,
                    None,
                    20.0,
                    "Vardiya1",
                    None,
                ),
                # Non-Piston 230-* work order must be filtered in Python even if mock returns it
                (
                    9103,
                    "210",
                    "1-CITIZEN (Cincom)",
                    "01-16-02-002",
                    "ARZ02",
                    "Çubuk Filtre İş Emri",
                    datetime(2026, 12, 9),
                    datetime(1900, 1, 1, 11, 0, 0),
                    None,
                    None,
                    15.0,
                    "Vardiya1",
                    "230-2600511",
                ),
                # Ç.F-1 / Ç.F-2 machines without WO must be excluded
                (
                    9104,
                    "901",
                    "Ç.F-1",
                    "01-99-01-001",
                    "ARZ03",
                    "Takım Değişimi",
                    datetime(2026, 12, 9),
                    datetime(1900, 1, 1, 11, 15, 0),
                    None,
                    None,
                    25.0,
                    "Vardiya1",
                    None,
                ),
                # KANAL FREZE / TAŞLAMA / GTM must be excluded
                (
                    9105,
                    "902",
                    "KANAL FREZE-1",
                    "01-99-02-001",
                    "ARZ04",
                    "Arıza",
                    datetime(2026, 12, 9),
                    datetime(1900, 1, 1, 11, 30, 0),
                    None,
                    None,
                    40.0,
                    "Vardiya1",
                    None,
                ),
                (
                    9106,
                    "903",
                    "TAŞLAMA-2",
                    "01-99-03-001",
                    "ARZ05",
                    "Arıza",
                    datetime(2026, 12, 9),
                    datetime(1900, 1, 1, 11, 45, 0),
                    None,
                    None,
                    10.0,
                    "Vardiya1",
                    None,
                ),
                (
                    9107,
                    "904",
                    "GTM-1",
                    "01-99-04-001",
                    "ARZ06",
                    "Arıza",
                    datetime(2026, 12, 9),
                    datetime(1900, 1, 1, 12, 0, 0),
                    None,
                    None,
                    12.0,
                    "Vardiya1",
                    None,
                ),
            ]
        return []

    monkeypatch.setattr(collector, "_query", filtered_query)
    snap = collector.collect_piston_snapshot(None, collector_id="filter-test", trigger_kind="manual")
    parsed = CpmPistonSnapshotPayload.model_validate(snap)

    assert len(seen_stoppage_sql) == 1
    assert "LIKE '320-%%'" in seen_stoppage_sql[0]
    assert [s.id for s in parsed.machineStoppages] == ["9102", "9101"]
    assert all((s.uretimNo or "").startswith("320-") or s.uretimNo is None for s in parsed.machineStoppages)


def test_batch1_downstream_machine_outputs_reconciliation_and_warehouse_transfers(monkeypatch):
    today = datetime.now(collector.ISTANBUL).date()
    recent_date = (today - collector.timedelta(days=5)).isoformat()
    run_day = datetime(today.year, today.month, today.day)

    def fake_query(_conn, sql: str, params=None):
        if "SELECT DISTINCT MALKOD FROM (" in sql:
            return [("R902745121",)]
        if "GROUP BY URETIMNO" in sql:
            return [("320-2600913", "R902745121", 900.0, recent_date, 1)]
        if "WITH LatestRuns AS" in sql:
            return [
                (
                    "320-2600913",
                    "UIE-010",
                    "010",
                    900.0,
                    10,
                    "010",
                    "CNC TORNA",
                    950.0,
                    10.0,
                    20,
                    "249",
                    "5-CITIZEN (Cincom)",
                    "01-16-02-006",
                    run_day,
                    datetime(1900, 1, 1, 8, 0, 0),
                    "Vardiya1",
                    10.0,
                ),
                (
                    "320-2600913",
                    "UIE-040",
                    "040",
                    900.0,
                    20,
                    "040",
                    "DELME",
                    930.0,
                    0.0,
                    20,
                    "358",
                    "TBT SL250-4 SELSA",
                    "01-16-09-003",
                    run_day,
                    datetime(1900, 1, 1, 11, 0, 0),
                    "Vardiya1",
                    0.0,
                ),
                # URTROT undercounts GKM (290) at 240 while URTRKO multi-shift/multi-machine sums to 240 + 681 = 921
                (
                    "320-2600913",
                    "UIE-290",
                    "",
                    900.0,
                    50,
                    "290",
                    "GÖZ KONTROL",
                    240.0,
                    0.0,
                    10,
                    "72",
                    "GKM-1 TEKNOSKOP",
                    "01-21-16-001",
                    run_day,
                    datetime(1900, 1, 1, 14, 0, 0),
                    "Vardiya1",
                    0.0,
                ),
            ]
        if "TABLE_NAME='URTRKO'" in sql:
            return [("URETIMNO",), ("ISMERKEZKOD",), ("KAYNAKKOD",), ("MIKTAR",), ("FIREMIKTAR",)]
        if "FROM dbo.URTRKH h" in sql and "LTRIM(RTRIM(h.ISMERKEZKOD))" in sql:
            return [("320-2600913", "290", "73", 11.0)]
        if "FROM dbo.URTRKO o" in sql and "LTRIM(RTRIM(o.ISMERKEZKOD)) AS ISMERKEZKOD" in sql:
            return [
                (
                    "320-2600913",
                    "040",
                    "358",
                    "TBT SL250-4 SELSA",
                    "01-16-09-003",
                    930.0,
                    0.0,
                    2,
                    run_day,
                    datetime(1900, 1, 1, 11, 0, 0),
                ),
                # Charge 913: 240 pcs on Teknoskop V1 + 681 pcs on Teknoskop V2 across shifts
                (
                    "320-2600913",
                    "290",
                    "72",
                    "GKM-1 TEKNOSKOP",
                    "01-21-16-001",
                    240.0,
                    0.0,
                    1,
                    run_day,
                    datetime(1900, 1, 1, 14, 0, 0),
                ),
                (
                    "320-2600913",
                    "290",
                    "73",
                    "GKM-2 TEKNOSKOP",
                    "01-21-16-002",
                    681.0,
                    0.0,
                    2,
                    run_day,
                    datetime(1900, 1, 1, 22, 15, 0),
                ),
            ]
        if "TABLE_NAME='STKHAR'" in sql:
            return [
                ("SIRKETNO",),
                ("DEPOKOD",),
                ("STOKGIRIS",),
                ("URETIMNO",),
                ("PARTINO",),
                ("EVRAKTARIH",),
                ("EVRAKSAAT",),
            ]
        if "FROM dbo.STKHAR h" in sql:
            assert "DEPOKOD" in sql and "145%%" in sql and "STOKGIRIS" in sql
            return [
                (
                    "320-2600913",
                    910.0,
                    run_day,
                    datetime(1900, 1, 1, 23, 5, 0),
                )
            ]
        return []

    monkeypatch.setattr(collector, "_query", fake_query)
    snap = collector.collect_piston_snapshot(None, collector_id="batch1-test", trigger_kind="manual")
    parsed = CpmPistonSnapshotPayload.model_validate(snap)

    wo = parsed.workOrders[0]
    assert wo.uretimNo == "320-2600913"
    # Reconciled GKM stage hits 910 good >= 900 target -> gkm-completed!
    assert wo.currentStage == "gkm-completed"
    assert wo.warehouseTransferredQty == 910.0
    assert wo.warehouseLastTransferAt == f"{today.isoformat()}T23:05:00+03:00"

    by_wc = {s.workCenterCode: s for s in wo.stages}
    assert len(by_wc["040"].machineOutputs) == 1
    assert by_wc["040"].machineOutputs[0].machineCode == "358"
    assert by_wc["040"].machineOutputs[0].goodQty == 930.0

    gkm = by_wc["290"]
    assert len(gkm.machineOutputs) == 2
    assert [(m.machineCode, m.totalProducedQty, m.scrapQty, m.goodQty) for m in gkm.machineOutputs] == [
        ("72", 240.0, 0.0, 240.0),
        ("73", 681.0, 11.0, 670.0),
    ]
    assert gkm.totalProducedQty == 921.0
    assert gkm.scrapQty == 11.0
    assert gkm.goodQty == 910.0
    assert gkm.producedQty == 910.0
    assert gkm.lastRunAt == f"{today.isoformat()}T22:15:00+03:00"


def test_batch1_warehouse_145_fallback_schema_hedefdepo_and_izlenebilirlik(monkeypatch):
    seen_sql: list[str] = []

    def fallback_query(_conn, sql: str, params=None):
        if "TABLE_NAME='STKHAR'" in sql:
            return [("HEDEFDEPOKOD",), ("MIKTAR",), ("IZLENEBILIRLIKNO",), ("TARIH",)]
        if "FROM dbo.STKHAR h" in sql:
            seen_sql.append(sql)
            return [("320-2600999", 450.0, date(2026, 12, 10), None)]
        return []

    monkeypatch.setattr(collector, "_query", fallback_query)
    res = collector._query_warehouse_145_transfers(None, ["320-2600999"])
    assert len(seen_sql) == 1
    assert "HEDEFDEPOKOD" in seen_sql[0]
    assert "IZLENEBILIRLIKNO" in seen_sql[0]
    assert "MIKTAR" in seen_sql[0]
    assert res == {
        "320-2600999": {
            "qty": 450.0,
            "lastTransferAt": "2026-12-10T00:00:00+03:00",
        }
    }


def test_batch1_stale_unclosed_october_orders_filtered_while_fresh_bekleyen_kept(monkeypatch):
    today = datetime.now(collector.ISTANBUL).date()
    fresh_date = (today - collector.timedelta(days=10)).isoformat()
    stale_date = (today - collector.timedelta(days=65)).isoformat()
    stale_run_dt = datetime(today.year, today.month, today.day) - collector.timedelta(days=60)
    recent_run_dt = datetime(today.year, today.month, today.day) - collector.timedelta(days=3)

    def fake_query(_conn, sql: str, params=None):
        if "SELECT DISTINCT MALKOD FROM (" in sql:
            return [("R902745121",)]
        if "GROUP BY URETIMNO" in sql:
            return [
                # 1. Fresh Bekleyen İş Emri (URETIMDURUM=0 within 45 days, no runs) -> KEEP
                ("320-FRESH-WAIT", "R902745121", 1000.0, fresh_date, 0),
                # 2. Stale unclosed October order with old run > 45 days ago -> FILTER OUT
                ("320-STALE-OCT-RUN", "R902745121", 1000.0, stale_date, 1),
                # 3. Stale unclosed October order with no runs at all -> FILTER OUT
                ("320-STALE-OCT-EMPTY", "R902745121", 1000.0, stale_date, 0),
                # 4. Historical October order that has recent stage activity within 45 days -> KEEP
                ("320-OLD-BUT-ACTIVE", "R902745121", 1000.0, stale_date, 1),
            ]
        if "WITH LatestRuns AS" in sql:
            return [
                ("320-FRESH-WAIT", "IE-1", "010", 1000.0, 10, "010", "CNC TORNA", 0.0, 0.0, 0, None, "", "", None, None, None, 0.0),
                ("320-STALE-OCT-RUN", "IE-2", "010", 1000.0, 10, "010", "CNC TORNA", 300.0, 0.0, 10, "249", "5-CITIZEN", "01-16-02-006", stale_run_dt, datetime(1900, 1, 1, 10, 0, 0), "V1", 0.0),
                ("320-STALE-OCT-EMPTY", "IE-3", "010", 1000.0, 10, "010", "CNC TORNA", 0.0, 0.0, 0, None, "", "", None, None, None, 0.0),
                ("320-OLD-BUT-ACTIVE", "IE-4", "010", 1000.0, 10, "010", "CNC TORNA", 900.0, 0.0, 20, "249", "5-CITIZEN", "01-16-02-006", stale_run_dt, datetime(1900, 1, 1, 10, 0, 0), "V1", 0.0),
                ("320-OLD-BUT-ACTIVE", "IE-4B", "290", 1000.0, 50, "290", "GÖZ KONTROL", 400.0, 0.0, 10, "72", "GKM-1", "01-21-16-001", recent_run_dt, datetime(1900, 1, 1, 16, 30, 0), "V2", 0.0),
            ]
        return []

    monkeypatch.setattr(collector, "_query", fake_query)
    snap = collector.collect_piston_snapshot(None, collector_id="stale-filter-test", trigger_kind="manual")
    parsed = CpmPistonSnapshotPayload.model_validate(snap)

    wo_ids = [wo.uretimNo for wo in parsed.workOrders]
    assert wo_ids == ["320-FRESH-WAIT", "320-OLD-BUT-ACTIVE"]
    assert parsed.workOrders[0].currentStage == "not-started"
    assert parsed.workOrders[0].orderStatus == 0


def test_batch1_non_piston_machine_activities_on_piston_lathes(monkeypatch):
    seen_non_piston_sql: list[str] = []
    seen_non_piston_params: list[tuple] = []

    def fake_query(_conn, sql: str, params=None):
        if "SELECT DISTINCT MALKOD FROM (" in sql:
            return [("R902745121",)]
        if "FROM dbo.MAMKYN" in sql:
            return [
                ("R902745121", "010", "010", "249", "5-CITIZEN (Cincom)", "01-16-02-006", 42.0),
                ("R902745121", "010", "010", "250", "6-CITIZEN (Cincom)", "01-16-02-007", 40.0),
                # Downstream 040 machine must NOT be included in lathe codes
                ("R902745121", "040", "040", "358", "TBT SL250-4 SELSA", "01-16-09-003", 51.0),
            ]
        if "WITH RankedNonPiston AS" in sql:
            seen_non_piston_sql.append(sql)
            seen_non_piston_params.append(params or ())
            return [
                # Latest non-Piston R&D run on 249
                ("249", "5-CITIZEN (Cincom)", "ARGE-260015", "R999000111", datetime(2026, 12, 10), datetime(1900, 1, 1, 15, 20, 0)),
                # Older non-Piston run on 249 must be superseded by latest
                ("249", "5-CITIZEN (Cincom)", "ARGE-260010", "R999000100", datetime(2026, 12, 8), datetime(1900, 1, 1, 9, 0, 0)),
                # A 320-* row must be excluded defensively in Python
                ("250", "6-CITIZEN (Cincom)", "320-2601111", "R902745121", datetime(2026, 12, 10), datetime(1900, 1, 1, 16, 0, 0)),
                # Valid non-Piston project order on 250
                ("250", "6-CITIZEN (Cincom)", "230-2600444", "F.00V.C15.100", datetime(2026, 12, 9), datetime(1900, 1, 1, 11, 15, 0)),
            ]
        return []

    monkeypatch.setattr(collector, "_query", fake_query)
    snap = collector.collect_piston_snapshot(None, collector_id="non-piston-test", trigger_kind="manual")
    parsed = CpmPistonSnapshotPayload.model_validate(snap)

    assert len(seen_non_piston_sql) == 1
    assert "NOT LIKE '320-%%'" in seen_non_piston_sql[0]
    # Params: (cutoff_date, '249', '250') — excludes 040 resource '358'
    assert set(seen_non_piston_params[0][1:]) == {"249", "250"}

    activities = parsed.nonPistonMachineActivities
    assert [(a.machineCode, a.uretimNo, a.product, a.lastRunAt) for a in activities] == [
        ("249", "ARGE-260015", "R999000111", "2026-12-10T15:20:00+03:00"),
        ("250", "230-2600444", "F.00V.C15.100", "2026-12-09T11:15:00+03:00"),
    ]


def test_batch1_downstream_urtrko_without_ismerkezkod_joins_urtrot_and_merges_shifts(monkeypatch):
    seen_sql: list[str] = []

    def fallback_query(_conn, sql: str, params=None):
        if "TABLE_NAME='URTRKO'" in sql:
            # No ISMERKEZKOD column on URTRKO -> must join dbo.URTROT via OPERASYONNO
            return [("URETIMNO",), ("OPERASYONNO",), ("KAYNAKKOD",), ("OPMIKTAR",)]
        if "FROM dbo.URTRKO o" in sql and "JOIN dbo.URTROT r" in sql:
            seen_sql.append(sql)
            return [
                ("320-2600913", "290", "72", "GKM-1 TEKNOSKOP", "01-21-16-001", 240.0, 0.0, 1, datetime(2026, 12, 10), datetime(1900, 1, 1, 14, 0, 0)),
                ("320-2600913", "290", "72", "GKM-1 TEKNOSKOP", "01-21-16-001", 681.0, 0.0, 1, datetime(2026, 12, 10), datetime(1900, 1, 1, 22, 30, 0)),
            ]
        return []

    monkeypatch.setattr(collector, "_query", fallback_query)
    outputs = collector._query_urtrko_downstream_machine_outputs(None, ["320-2600913"])
    assert len(seen_sql) == 1
    assert "r.OPERASYONNO=o.OPERASYONNO" in seen_sql[0]
    gkm_outputs = outputs[("320-2600913", "290")]
    assert len(gkm_outputs) == 1
    assert gkm_outputs[0]["machineCode"] == "72"
    assert gkm_outputs[0]["totalProducedQty"] == 921.0
    assert gkm_outputs[0]["goodQty"] == 921.0
    assert gkm_outputs[0]["runCount"] == 2
    assert gkm_outputs[0]["lastRunAt"] == "2026-12-10T22:30:00+03:00"


def test_warehouse_145_checks_both_hedefdepo_and_depo_even_with_stokgiris(monkeypatch):
    seen_sql: list[str] = []

    def dual_depot_query(_conn, sql: str, params=None):
        if "TABLE_NAME='STKHAR'" in sql:
            return [
                ("SIRKETNO",),
                ("DEPOKOD",),
                ("HEDEFDEPOKOD",),
                ("STOKGIRIS",),
                ("STOKCIKIS",),
                ("MIKTAR",),
                ("KULLANILANMIKTAR",),
                ("URETIMNO",),
                ("EVRAKTARIH",),
                ("EVRAKSAAT",),
            ]
        if "FROM dbo.STKHAR h" in sql:
            seen_sql.append(sql)
            return [("320-2600913", 1839.0, date(2026, 12, 12), datetime(1900, 1, 1, 16, 45, 0))]
        return []

    monkeypatch.setattr(collector, "_query", dual_depot_query)
    res = collector._query_warehouse_145_transfers(None, ["320-2600913"])
    assert len(seen_sql) == 1
    assert "HEDEFDEPOKOD" in seen_sql[0]
    assert "DEPOKOD" in seen_sql[0]
    assert "COALESCE(" in seen_sql[0]
    assert "KULLANILANMIKTAR" in seen_sql[0]
    assert "MIKTAR" in seen_sql[0]
    assert "STOKGIRIS" in seen_sql[0]
    assert res == {
        "320-2600913": {
            "qty": 1839.0,
            "lastTransferAt": "2026-12-12T16:45:00+03:00",
        }
    }


def test_warehouse_145_only_counts_inbound_movements_and_keeps_date_and_time_together(monkeypatch):
    import sqlite3
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE STKHAR(URETIMNO, DEPOKOD, HEDEFDEPOKOD, STOKGIRIS, STOKCIKIS, MIKTAR, EVRAKTARIH, EVRAKSAAT)")
    db.executemany("INSERT INTO STKHAR VALUES(?,?,?,?,?,?,?,?)", [
        ("out", "145H", "800", 0, 750, 750, "2026-12-14", "16:00:00"),
        ("out2", "145H", "", 0, 750, 750, "2026-12-14", "16:00:00"),
        ("receipt", "145H", "", 200, 0, 250, "2026-12-11", "18:30:00"),
        ("receipt", "196", "145H", 0, 500, 500, "2026-12-12", "09:00:00"),
        ("internal", "145H", "145", 200, 0, 200, "2026-12-12", "09:00:00"),
    ])

    def query(_conn, sql, params=None):
        if "INFORMATION_SCHEMA" in sql:
            return [(r[1],) for r in db.execute("PRAGMA table_info(STKHAR)")]
        sql = sql.replace("dbo.", "").replace("WITH (NOLOCK)", "").replace("ISNULL(", "IFNULL(")
        rows = db.execute(sql.replace("%s", "?").replace("%%", "%"), params)
        return [(wo, qty, date.fromisoformat(day), datetime.fromisoformat("1900-01-01T"+clock))
                for wo, qty, day, clock in rows]

    monkeypatch.setattr(collector, "_query", query)
    rows = collector._query_warehouse_145_transfers(None, ["out", "out2", "receipt", "internal"])
    assert rows == {"receipt": {"qty": 700, "lastTransferAt": "2026-12-12T09:00:00+03:00"}}

def test_main_lan_capture_round_trip(cpm_env, monkeypatch, tmp_path):
    """Separate document evidence and both original scrap totals from delivery."""
    import gzip
    import json
    import sqlite3

    # The December examples use anonymized charge IDs. The source report
    # has 13 different rows, across four days, with 20,537 pieces in total.
    cases = [(10, 981), (10, 2008), (10, 416), (10, 513), (10, 1920),
             (11, 986), (11, 1951), (11, 1985), (11, 2067), (12, 1969),
             (12, 1812), (12, 1880), (14, 2049)]
    orders = {f"320-{i}": (day, qty) for i, (day, qty) in enumerate(cases)}
    db = sqlite3.connect(":memory:")
    db.execute("""CREATE TABLE STKHAR(SIRKETNO,EVRAKTIP,EVRAKNO,SIRANO,ID,EVRAKTARIH,
               MALKOD,SERINO,DEPOKOD2,DEPOKOD,MIKTAR,KULLANILANMIKTAR,KAYITDURUM,
               EVRAKDURUM,GIRISCIKIS,SONKAYNAKEVRAKNO,SONKAYNAKSIRANO)""")
    db.execute("CREATE TABLE SERKRT(SIRKETNO,MALKOD,SERINO,MKOD4)")
    for wo, (day, qty) in orders.items():
        db.executemany("INSERT INTO SERKRT VALUES('17','P',?,?)", [(wo, wo), (wo, wo)])
        for kind, doc, src, dst, direction in [(3, wo, "196", "145H", 1),
                                                (2, "T"+wo, "196", "145H", 1),
                                                (2, "T"+wo, "145H", "196", 0)]:
            db.execute("INSERT INTO STKHAR VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                       ("17", kind, doc, 1, doc+str(direction), f"2026-12-{day}", "P", wo, dst, src,
                        qty, qty, 1, 1, direction, wo, 1))
    db.executemany("INSERT INTO STKHAR VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", [
        ("17", 51, "F", 1, 1, "2026-12-10", "P", "320-10", "145", "320", 14, 14, 1, 1, 1, "", 0),
        ("17", 2, "G", 1, 2, "2026-12-10", "P", "320-10", "196", "145H", 18, 18, 1, 1, 1, "", 0),
        ("18", 3, "H", 1, 3, "2026-12-10", "P", "320-10", "145H", "196", 7, 7, 1, 1, 1, "", 0),
        ("17", 3, "I", 1, 4, "2026-12-10", "OTHER", "320-10", "145H", "196", 9, 9, 1, 1, 1, "", 0),
    ])
    for table in ("URTRKO", "URTRKH"):
        db.execute(f"CREATE TABLE {table}(SIRKETNO,EVRAKTIP,URETIMNO,EVRAKNO,OPERASYONNO,ID,KAYNAKKOD,MIKTAR)")
    db.executemany("INSERT INTO URTRKO VALUES(?,?,?,?,?,?,?,?)",
                   [("17", 54, "320-10", "T1", 10, i, "M", 150 if i < 13 else 148) for i in range(1, 14)])
    db.executemany("INSERT INTO URTRKH VALUES(?,?,?,?,?,?,?,?)",
                   [("17", 54, "320-10", "T1", 10, i, "M", q) for i, q in enumerate((23, 1))])
    monkeypatch.setattr(collector, "__file__", str(tmp_path / "collector.py"))
    (tmp_path / "cpm_review_orders.txt").write_text("320-10\n")

    def query(_conn, sql, params=None):
        if "SELECT DISTINCT MALKOD FROM (" in sql:
            return [("P",)]
        if "GROUP BY URETIMNO" in sql:
            return [(wo, "P", 1950, date.today(), 1) for wo in orders]
        if "WITH LatestRuns AS" in sql:
            # The two inputs here are illustrative. Either can be the larger.
            return [(wo, no, wc, 1950, op, wc, "test", total, fire, 10, "M", "test", "",
                     datetime.now(), None, "V", detail) for wo in orders
                    for no, wc, op, total, fire, detail in
                    [("T1", "010", 10, 1948, 23, 24), ("D1", "040", 20, 1844, 0, None)]]
        if "INFORMATION_SCHEMA" in sql:
            if "TABLE_NAME=%s" in sql:
                name = params[0]
            elif "TABLE_NAME='STKHAR'" in sql:
                name = "STKHAR"
            else:
                return []
            assert name in {"STKHAR", "SERKRT", "URTRKO", "URTRKH"}
            return [(r[1],) for r in db.execute(f"PRAGMA table_info({name})")]
        if "dbo.SERKRT" in sql or "FROM dbo.STKHAR h" in sql or ("FROM dbo.URTR" in sql and "o.URETIMNO, o.EVRAKNO" in sql):
            return db.execute(sql.replace("dbo.", "").replace("%s", "?"), params).fetchall()
        return []

    monkeypatch.setattr(collector, "_query", query)
    snap = collector.collect_piston_snapshot(None, collector_id="selsa-lan-collector", trigger_kind="manual")
    client = TestClient(app)
    headers = {"X-CPM-Collector-Token": "batch6-collector-token", "Content-Encoding": "gzip"}

    def ingest(data):
        return client.post("/api/cpm/collector/ingest", content=gzip.compress(json.dumps(data).encode()), headers=headers)

    result = ingest(snap)
    assert result.status_code == 200, result.text[:300]
    assert ingest(snap).json()["snapshotId"] == result.json()["snapshotId"]
    loaded = client.get("/api/cpm/latest", headers=_auth_headers()).json()["snapshot"]
    by = {x["uretimNo"]: x for x in loaded["workOrders"]}
    assert set(by) == set(orders)
    assert all(x["warehouse145hStatus"] == "read" and x["warehouseTransferredQty"] == 0 for x in by.values())
    docs = [d for x in by.values() for d in x["warehouse145hDocuments"]]
    assert len(docs) == 13 and sum(d["quantity"] for d in docs) == 20537
    assert {d["trace"]: (int(d["documentAt"][-2:]), d["quantity"]) for d in docs} == orders
    record = by["320-10"]
    assert sorted(m["quantity"] for m in record["otherStockMovements"]) == [14, 18]
    turning, drilling = record["stages"]
    assert (turning["operationScrapQty"], turning["detailScrapQty"], turning["scrapQty"]) == (23, 24, 24)
    assert (drilling["operationScrapQty"], drilling.get("detailScrapQty")) == (0, None)
    assert len(turning["operationRuns"]) == 13
    assert sum(r["quantity"] for r in turning["operationRuns"]) == 1948
    assert [r["quantity"] for r in turning["scrapEntries"]] == [23, 1]
    assert turning["goodQty"] - drilling["operationTotalQty"] == 80
    assert by["320-0"]["stages"][0].get("operationRuns") is None
    line = snap["workOrders"][0]["warehouse145hDocuments"][0]
    for field, val in (("trace", "other"), ("product", "other"), ("destination", "145"),
                       ("source", "145H"), ("documentAt", "2026-02-31")):
        original = line[field]
        line[field] = val
        assert ingest(snap).status_code == 422
        line[field] = original
    snap["workOrders"][0]["warehouse145hDocuments"].append(line)
    assert ingest(snap).status_code == 422
    assert client.get("/api/cpm/latest", headers=_auth_headers()).json()["snapshot"]["snapshotId"] == loaded["snapshotId"]


def test_document_read_distinguishes_absence_conflict_and_partial_lines(monkeypatch):
    order = {"uretimNo": "320-1", "product": "P"}
    columns = ("SIRKETNO EVRAKTIP EVRAKNO ID EVRAKTARIH MALKOD DEPOKOD2 DEPOKOD MIKTAR SERINO "
               "MKOD4 SIRANO KAYITDURUM EVRAKDURUM KULLANILANMIKTAR GIRISCIKIS SONKAYNAKEVRAKNO SONKAYNAKSIRANO")
    rows = []

    def query(_, sql, params=None):
        if "INFORMATION_SCHEMA" in sql:
            return [(name,) for name in columns.split()]
        return rows

    monkeypatch.setattr(collector, "_query", query)
    def read():
        row = dict(order)
        collector._read_stock_evidence(None, [row], set())
        return row

    assert read()["warehouse145hDocuments"] == []
    rows.extend([("320-1", "P", "A", i, i, f"2026-12-{day}", qty, "196", "145H", 1, 1, qty, 1, 0, 1)
                 for i, day, qty in [(1, 12, 1812), (2, 14, 12)]])
    assert [(x["documentAt"], x["quantity"], x["cancellationCode"]) for x in read()["warehouse145hDocuments"]] == [
        ("2026-12-12", 1812, "0"), ("2026-12-14", 12, "0")]
    for index, value in [(4, 99), (6, -5), (7, "145H"), (9, 0), (10, 0), (11, 12), (12, 0), (13, 1), (14, 0), (14, 2)]:
        conflict = list(rows[0])
        conflict[index] = value
        rows.append(tuple(conflict))
        assert read()["warehouse145hStatus"] == "review" and "warehouse145hDocuments" not in read()
        rows.pop()
    columns = "MIKTAR"
    assert read()["warehouse145hStatus"] == "schema-mismatch"
    monkeypatch.setattr(collector, "_query", lambda *args: 1 / 0)
    assert read()["warehouse145hStatus"] == "unavailable"


def test_rz_source_quantities_count_unique_components_and_block_unproved_shares(monkeypatch):
    from app.cpm.models import CpmWarehouseDocument

    def read(items):
        line = dict(lineId='["3","A1","2"]', product="P", trace="320-X", quantity=2513,
                    documentAt="2026-12-17", source="196", destination="145H", cancellationCode="0")
        order = dict(warehouse145hStatus="read", warehouse145hDocuments=[line])
        rows = [("A1", 2, "P", "S", 2513, "RZ123", 1, 2513, *item, "196", "196", 1) for item in items]
        monkeypatch.setattr(collector, "_query", lambda *_: rows)
        collector._attach_package_sources(None, [order])
        return CpmWarehouseDocument.model_validate(line).model_dump()

    packed = (1, 0, 2513, "320-X")
    own = (2, 1, 1994, "320-X")
    other = (3, 1, 519, "320-Y")
    verified = read([packed, own, own, other])
    assert verified["ownQuantity"] == 1994 and verified["quantity"] == 2513
    assert verified["packageNumber"] == "RZ123"
    assert "packageReview" not in verified
    for items in [[packed, own], [packed, own, other, (3, 1, 519, "320-X")],
                  [packed, own, (3, 1, 519, None)], [packed, own, other, (4, 0, 2513, "320-X")]]:
        blocked = read(items)
        assert blocked["packageReview"] and "ownQuantity" not in blocked
    for changes in [dict(ownQuantity=2514), dict(packageReview=True), dict(packageNumber=None)]:
        with pytest.raises(ValueError):
            CpmWarehouseDocument.model_validate({**verified, **changes})


def test_filter_main_collector_reads_230_documents_without_enabling_piston_operations(monkeypatch):
    def query(conn, sql, params=None):
        if "SELECT DISTINCT MALKOD FROM (" in sql:
            return [("F.00V.C15.100",)]
        if "GROUP BY URETIMNO" in sql:
            return [("230-2600001", "F.00V.C15.100", 1000, "2026-01-01", 1)]
        if "WITH LatestRuns AS" in sql:
            return [("230-2600001", "T1", "V", 1000, 10, "011", "test", 1000, 0, 10,
                     "M", "test", "", datetime.now(), None, "V", 0)]
        return []

    def read(conn, orders, detail):
        assert not detail
        for order in orders:
            order.update(warehouse145hStatus="read", warehouse145hDocuments=[dict(
                lineId='["3","X","1"]', trace=order["uretimNo"], product=order["product"],
                source="196", destination="145H", cancellationCode="0", quantity=700,
                documentAt="2026-01-02")])

    monkeypatch.setattr(collector, "_query", query)
    monkeypatch.setattr(collector, "_read_stock_evidence", read)
    snap = collector.collect_cubuk_filtre_snapshot(None, collector_id="selsa-lan-collector", trigger_kind="manual")
    parsed = CpmPistonSnapshotPayload.model_validate(snap)
    assert parsed.workOrders[0].warehouse145hDocuments[0].quantity == 700
    assert parsed.workOrders[0].warehouseTransferredQty == 0
    snap["workOrders"][0]["uretimNo"] = "320-2600001"
    snap["workOrders"][0]["warehouse145hDocuments"][0]["trace"] = "320-2600001"
    with pytest.raises(ValueError):
        CpmPistonSnapshotPayload.model_validate(snap)


def test_piston_warehouse_inventory_is_separate_from_kg_and_survives_ingest(cpm_env, monkeypatch):
    """MAIN-336. An unreferenced steel is in scope. Other stock units stay read-only."""
    def fake_query(_conn, sql, params=None):
        if "SELECT DISTINCT MALKOD FROM (" in sql:
            return [("P1",)]
        if "FROM dbo.MAMKRT" in sql:
            return [("P1", "010", "ZNEW", "New steel", 20, "GRAM")]
        if "FROM dbo.STKKRT" in sql and "KAYITDURUM" in sql:
            return [(k,) for k in ("Z170019", "Z170018") if k in params]
        if "FROM dbo.VW_STKDRM" in sql and "s.BIRIM" in sql:
            inventory = [
                ("Z170019", "Ø37", "KG", "141", "H", 100),
                ("Z170019", "Ø37", "KG", "250", "Other", 9),
                ("ZNEW", "New steel", "KG", "320", "P", 12.5),
                ("ZNEW", "New steel", "KG", "960", "F", 70),
                ("P1", "Part", "ADET", "320", "P", 7),
                ("OIL", "Oil", "LITRE", "141", "H", 1.025),
                ("OIL", "Oil", "LITRE", "320", "P", -1.025),
                ("RAG", "Cloth", "KG", "141", "H", 3.000002),
            ]
            return [r for r in inventory if r[0] in params or ("v.DEPOKOD IN ('141', '320')" in sql and r[3] in {"141", "320"})]
        return []

    monkeypatch.setattr(collector, "_query", fake_query)
    snap = collector.collect_piston_snapshot(None, collector_id="local-test", trigger_kind="manual")
    raw = {r["materialCode"]: r["totalAvailableKg"] for r in snap["rawMaterials"]}
    assert raw == {"Z170018": 0, "Z170019": 100, "ZNEW": 12.5}
    assert len(snap["parameters"]["bomWeights"]) == 1
    rows = {r["materialCode"]: (r["unit"], r["depot141"], r["depot320"]) for r in snap["warehouseStocks"]}
    assert rows == {"Z170019": ("KG", 100, 0), "ZNEW": ("KG", 0, 12.5), "OIL": ("LITRE", 1.025, -1.025),
                    "RAG": ("KG", 3.000002, 0), "P1": ("ADET", 0, 7)}
    api = TestClient(app)
    def ingest(body):
        return api.post("/api/cpm/collector/ingest", json=body, headers={"X-CPM-Collector-Token": "batch6-collector-token"})
    first = ingest(snap)
    assert first.status_code == 200 and first.json()["counts"]["warehouseStocks"] == 5
    loaded = api.get("/api/cpm/latest", headers=_auth_headers()).json()["snapshot"]
    assert loaded["warehouseStocks"] == snap["warehouseStocks"]
    assert ingest({**snap, "warehouseStocks": []}).json()["snapshotId"] != first.json()["snapshotId"]
    legacy = {k: v for k, v in snap.items() if k != "warehouseStocks"}
    assert "warehouseStocks" not in CpmPistonSnapshotPayload.model_validate(legacy).model_dump()
    for bad in ({"area": "cubuk-filtre"}, {"warehouseStocks": snap["warehouseStocks"] * 2},
                {"warehouseStocks": [{**snap["warehouseStocks"][0], "depot320": float("inf")}]}):
        with pytest.raises(ValueError):
            CpmPistonSnapshotPayload.model_validate({**snap, **bad})
