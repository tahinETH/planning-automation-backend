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

