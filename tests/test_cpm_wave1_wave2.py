"""Backend validation and role-permission tests for CPM Wave 1 (and Wave 2 additions)."""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest

from app import database as db
from app.auth import create_test_session
from app.config import settings
from app.main import app
from app.planning_delta import build_delta


@pytest.fixture
def wave_workspace(tmp_path, monkeypatch):
    monkeypatch.setattr(
        db,
        "settings",
        SimpleNamespace(database_path=tmp_path / "wave.sqlite", upload_dir=tmp_path / "uploads"),
    )
    db.init_database()
    fixture = json.loads((Path(__file__).parent / "fixtures/collaboration.json").read_text())
    db.save_planning_state(
        fixture["seed"],
        can_manage_settings=True,
        flow_settings_version=1,
        route_placement_version=1,
        production_split_version=1,
        process_wait_settings_version=1,
        stock_planning_version=1,
        monthly_planning_version=1,
    )
    return TestClient(app)


def _headers(role: str = "admin") -> dict[str, str]:
    token = create_test_session(settings.admin_password, role)
    return {"Authorization": f"Bearer {token}", "X-Production-Area": "torna"}


def _patch_state(client: TestClient, candidate: dict, role: str, tx_id: str):
    current = db.planning_state()
    payload = {
        "version": 1,
        "transactionId": tx_id,
        "expectedUpdatedAt": current["updatedAt"],
        "baseHash": current["stateHash"],
        "delta": build_delta(current["seed"], candidate),
        "mode": "planning",
        "force": False,
        "flowSettingsVersion": 1,
        "routePlacementVersion": 1,
        "productionSplitVersion": 1,
        "processWaitSettingsVersion": 1,
        "stockPlanningVersion": 1,
        "monthlyPlanningVersion": 1,
    }
    return client.patch("/api/planning-state", json=payload, headers=_headers(role))


def test_wave1_raw_material_and_process_stock_provenance_roundtrip_and_roles(wave_workspace: TestClient):
    world = db.planning_state()
    seed = world["seed"]

    # Admin saves rawMaterialSettings with provenance + previousManualEntry
    next_seed = deepcopy(seed)
    next_seed["rawMaterialSettings"] = {
        "scrapPercent": 2,
        "stockDate": "2026-11-30",
        "lastCpmSyncedAt": "2026-11-30T15:00:00+03:00",
        "stocks": [
            {
                "materialCode": "Z170004",
                "kg": 6240.5,
                "provenance": {
                    "source": "cpm-auto",
                    "cpmCapturedAt": "2026-11-30T15:00:00+03:00",
                    "cpmValue": 6240.5,
                    "previousManualEntry": {
                        "value": 5000,
                        "enteredAt": "2026-11-30T11:00:00+03:00",
                        "supersededAt": "2026-11-30T15:00:00+03:00",
                    },
                },
            }
        ],
    }
    save_resp = _patch_state(wave_workspace, next_seed, "admin", "w1-mat-1")
    assert save_resp.status_code == 200, save_resp.text
    saved_world = db.planning_state()
    assert saved_world["seed"]["rawMaterialSettings"]["stocks"][0]["provenance"]["previousManualEntry"]["value"] == 5000

    # Non-admin cannot modify rawMaterialSettings (403)
    bad_raw = deepcopy(saved_world["seed"])
    bad_raw["rawMaterialSettings"]["stocks"][0]["kg"] = 9999
    for idx, role in enumerate(("operator", "viewer")):
        deny_resp = _patch_state(wave_workspace, bad_raw, role, f"w1-deny-{idx}")
        assert deny_resp.status_code == 403

    # Planner/operator in Ortak plan CAN save processStockSettings with openingProvenance
    first_piston_product = next(
        p["product"] for p in saved_world["seed"]["products"] if p.get("setupFamily", "piston") == "piston"
    )
    stock_seed = deepcopy(saved_world["seed"])
    stock_settings = deepcopy(
        stock_seed.get("processStockSettings")
        or {
            "version": 1,
            "limits": [
                {"groupId": "turning-end", "min": 7372, "max": 20412},
                {"groupId": "drilling-end", "min": 5671, "max": 11340},
                {"groupId": "visual-front", "min": 5671, "max": 14742},
                {"groupId": "warehouse", "min": 56702, "max": 113402},
            ],
            "scrap": [],
            "openingDate": "",
            "opening": [],
        }
    )
    stock_settings["openingDate"] = "2026-11-30"
    stock_settings["cpmReconciledAt"] = "2026-11-30T15:00:00+03:00"
    stock_settings["opening"] = [{"groupId": "turning-end", "product": first_piston_product, "quantity": 490}]
    stock_settings["openingProvenance"] = {
        f"turning-end:{first_piston_product}": {
            "source": "cpm-auto",
            "cpmCapturedAt": "2026-11-30T15:00:00+03:00",
            "cpmValue": 490,
            "previousManualEntry": {
                "value": 800,
                "enteredAt": "2026-11-30T10:00:00+03:00",
                "supersededAt": "2026-11-30T15:00:00+03:00",
            },
        }
    }
    stock_seed["processStockSettings"] = stock_settings
    stock_resp = _patch_state(wave_workspace, stock_seed, "operator", "w1-stk-1")
    assert stock_resp.status_code == 200, stock_resp.text
    stock_saved = db.planning_state()
    assert stock_saved["seed"]["processStockSettings"]["openingProvenance"][f"turning-end:{first_piston_product}"]["cpmValue"] == 490

    # Invalid provenance group key is rejected with 422
    invalid_seed = deepcopy(stock_saved["seed"])
    invalid_seed["processStockSettings"]["openingProvenance"] = {
        f"bad-group:{first_piston_product}": {"source": "cpm-auto"}
    }
    bad_resp = _patch_state(wave_workspace, invalid_seed, "admin", "w1-stk-bad")
    assert bad_resp.status_code == 422


def _expected_basis(seed: dict) -> str:
    from app.planning_delta import state_hash

    return state_hash({**seed, "chargeJourneyNotes": [], "planningEvents": []})


def test_wave2_sync_cpm_turning_progress_command_idempotency_and_roles(wave_workspace: TestClient):
    world = db.planning_state()
    seed = deepcopy(world["seed"])
    prod = seed["products"][0]["product"]
    seed["machines"][0]["currentJob"] = {
        "workOrder": "320-2600747",
        "product": prod,
        "quantity": 1920,
        "originalQuantity": 1920,
        "remainingQuantity": 400,
        "start": 46266,
        "end": 46269,
        "dailyRate": 729,
        "diameter": "Ø 19,8",
        "cpmProvenance": {
            "source": "manual",
            "manualEditedAt": "2026-11-30T11:00:00+03:00",
            "manualEditedBy": "Planlamacı",
        },
    }
    db.save_planning_state(
        seed,
        world["updatedAt"],
        mode="operational",
        can_manage_settings=True,
        flow_settings_version=1,
        route_placement_version=1,
        production_split_version=1,
        process_wait_settings_version=1,
        stock_planning_version=1,
        monthly_planning_version=1,
    )

    world = db.planning_state()
    old_basis = _expected_basis(world["seed"])
    cmd_payload = {
        "requestId": "w2-trn-cmd-1",
        "expectedBasis": old_basis,
        "command": {
            "kind": "syncCpmTurningProgress",
            "args": [
                [
                    {
                        "machineId": "C-01",
                        "machineName": seed["machines"][0]["name"],
                        "product": prod,
                        "workOrder": "320-2600747",
                        "assignedQty": 1920,
                        "currentRemaining": 400,
                        "nextRemaining": 210,
                        "cpmProducedQty": 1710,
                        "cpmCapturedAt": "2026-11-30T15:00:00+03:00",
                        "nextProvenance": {
                            "source": "cpm-auto",
                            "cpmCapturedAt": "2026-11-30T15:00:00+03:00",
                            "cpmValue": 210,
                            "previousManualEntry": {
                                "value": 400,
                                "enteredAt": "2026-11-30T11:00:00+03:00",
                                "supersededAt": "2026-11-30T15:00:00+03:00",
                            },
                        },
                    }
                ]
            ],
        },
    }

    # Unauthenticated request is rejected with 401
    unauth_resp = wave_workspace.post("/api/production/commands", json=cmd_payload)
    assert unauth_resp.status_code == 401

    # Older CPM timestamp cannot overwrite a newer manual edit (422)
    older_payload = deepcopy(cmd_payload)
    older_payload["requestId"] = "w2-trn-older"
    older_payload["command"]["args"][0][0]["cpmCapturedAt"] = "2026-11-30T10:30:00+03:00"
    older_resp = wave_workspace.post("/api/production/commands", json=older_payload, headers=_headers("operator"))
    assert older_resp.status_code == 422

    # Manual-locked Piston turning job rejects even a fresher CPM shift unless releaseManualLock=True (422)
    locked_resp = wave_workspace.post("/api/production/commands", json=cmd_payload, headers=_headers("operator"))
    assert locked_resp.status_code == 422
    assert "manuel kilitli" in locked_resp.text.lower()

    # Explicitly releasing the manual lock succeeds (200), adopts CPM 210, and preserves previousManualEntry
    unlock_payload = deepcopy(cmd_payload)
    unlock_payload["requestId"] = "w2-trn-unlock-1"
    unlock_payload["command"]["args"][0][0]["releaseManualLock"] = True
    op_resp = wave_workspace.post("/api/production/commands", json=unlock_payload, headers=_headers("operator"))
    assert op_resp.status_code == 200, op_resp.text
    op_body = op_resp.json()
    assert op_body["replayed"] is False

    updated_seed = db.planning_state()["seed"]
    c01_job = updated_seed["machines"][0]["currentJob"]
    assert c01_job["remainingQuantity"] == 210
    assert c01_job["cpmProvenance"]["source"] == "cpm-auto"
    assert c01_job["cpmProvenance"]["previousManualEntry"]["value"] == 400

    # Idempotent replay returns replayed=True
    replay_resp = wave_workspace.post("/api/production/commands", json=unlock_payload, headers=_headers("operator"))
    assert replay_resp.status_code == 200, replay_resp.text
    assert replay_resp.json()["replayed"] is True

    # Stale expectedBasis with new requestId returns 409 conflict
    stale_payload = {**unlock_payload, "requestId": "w2-trn-stale"}
    stale_resp = wave_workspace.post("/api/production/commands", json=stale_payload, headers=_headers("operator"))
    assert stale_resp.status_code == 409


def test_wave2_sync_cpm_turning_auto_completions_end_to_end(wave_workspace: TestClient):
    world = db.planning_state()
    seed = deepcopy(world["seed"])
    prod = seed["products"][0]["product"]
    seed["machines"][0]["currentJob"] = {
        "workOrder": "320-2600921",
        "product": prod,
        "quantity": 1000,
        "originalQuantity": 1000,
        "remainingQuantity": 120,
        "start": 46266,
        "end": 46269,
        "dailyRate": 729,
        "diameter": "Ø 19,8",
        "cpmProvenance": {
            "source": "cpm-auto",
            "cpmCapturedAt": "2026-11-30T10:00:00+03:00",
            "cpmValue": 120,
        },
    }
    db.save_planning_state(
        seed,
        world["updatedAt"],
        mode="operational",
        can_manage_settings=True,
        flow_settings_version=1,
        route_placement_version=1,
        production_split_version=1,
        process_wait_settings_version=1,
        stock_planning_version=1,
        monthly_planning_version=1,
    )

    world = db.planning_state()
    basis = _expected_basis(world["seed"])

    # Below 95% (850/1000) is rejected by collaboration runtime (422)
    low_payload = {
        "requestId": "w2-auto-low",
        "expectedBasis": basis,
        "command": {
            "kind": "syncCpmTurningAutoCompletions",
            "args": [
                [
                    {
                        "machineId": "C-01",
                        "machineName": seed["machines"][0]["name"],
                        "product": prod,
                        "workOrder": "320-2600921",
                        "assignedQty": 1000,
                        "appRemainingQty": 120,
                        "cpmProducedQty": 850,
                        "cpmTotalProducedQty": 850,
                        "cpmScrapQty": 0,
                        "cpmStage": "drilling-queue",
                        "cpmCapturedAt": "2026-11-30T15:00:00+03:00",
                        "cpmLastRunAt": "2026-11-30T14:30:00+03:00",
                        "completedAtSerial": 46268.5,
                        "completionRatio": 0.85,
                        "triggerReason": "closed-within-threshold",
                    }
                ]
            ],
        },
    }
    low_resp = wave_workspace.post("/api/production/commands", json=low_payload, headers=_headers("operator"))
    assert low_resp.status_code == 422

    # 999/1000 (>=95%) succeeds end-to-end through Phase 1 pilot guard + Node runtime
    ok_payload = deepcopy(low_payload)
    ok_payload["requestId"] = "w2-auto-999"
    ok_payload["command"]["args"][0][0]["cpmProducedQty"] = 999
    ok_payload["command"]["args"][0][0]["cpmTotalProducedQty"] = 1000
    ok_payload["command"]["args"][0][0]["cpmScrapQty"] = 1
    ok_payload["command"]["args"][0][0]["completionRatio"] = 0.999
    ok_resp = wave_workspace.post("/api/production/commands", json=ok_payload, headers=_headers("operator"))
    assert ok_resp.status_code == 200, ok_resp.text

    after = db.planning_state()["seed"]
    hist_good = [h for h in after.get("productionHistory", []) if h.get("workOrder") == "320-2600921" and h.get("inventoryStatus") == "semi-finished"]
    hist_scrap = [h for h in after.get("productionHistory", []) if h.get("workOrder") == "320-2600921" and h.get("inventoryStatus") == "scrapped"]
    assert len(hist_good) == 1 and hist_good[0]["completedQuantity"] == 999
    assert len(hist_scrap) == 1 and hist_scrap[0]["completedQuantity"] == 1
    assert after["machines"][0]["currentJob"].get("workOrder") != "320-2600921"


def test_wave2_sync_cpm_wip_lots_command_stage_and_scrap(wave_workspace: TestClient, monkeypatch):
    monkeypatch.setenv("CPM_PILOT_MODE", "unrestricted")
    world = db.planning_state()
    seed = deepcopy(world["seed"])
    seed["productionHistory"] = [
        {
            "id": "hist-w2-1",
            "product": "R902745116",
            "workOrder": "320-2600734",
            "machineId": "C-01",
            "machineName": "CITIZEN 1",
            "process": "turning",
            "start": 46266,
            "completedAt": 46267,
            "plannedEnd": 46267,
            "originalQuantity": 2010,
            "completedQuantity": 2010,
            "inventoryStatus": "semi-finished",
            "archivedAt": "2026-11-24T12:00:00Z",
        }
    ]
    seed["wipLots"] = [
        {
            "id": "wip-w2-1",
            "sourceHistoryEntryId": "hist-w2-1",
            "workOrder": "320-2600734",
            "product": "R902745116",
            "family": "piston",
            "originalQuantity": 2010,
            "availableQuantity": 2010,
            "deliveredQuantity": 0,
            "scrappedQuantity": 0,
            "stage": "drilling-queue",
            "nextProcess": "drilling",
            "readyAt": 46267,
            "completedSteps": [
                {
                    "process": "turning",
                    "resourceId": "C-01",
                    "resourceName": "CITIZEN 1",
                    "start": 46266,
                    "end": 46267,
                    "quantity": 2010,
                    "recordedAt": "2026-11-24T12:00:00Z",
                }
            ],
            "cpmProvenance": {
                "source": "manual",
                "manualEditedAt": "2026-11-25T10:00:00+03:00",
            },
            "createdAt": "2026-11-24T12:00:00Z",
            "updatedAt": "2026-11-24T12:00:00Z",
        }
    ]
    db.save_planning_state(
        seed,
        world["updatedAt"],
        mode="operational",
        can_manage_settings=True,
        flow_settings_version=1,
        route_placement_version=1,
        production_split_version=1,
        process_wait_settings_version=1,
        stock_planning_version=1,
        monthly_planning_version=1,
    )

    snapshot = {
        "schemaVersion": 1,
        "area": "torna",
        "company": "17",
        "collectorId": "test-collector",
        "triggerKind": "scheduled-15m",
        "startedAt": "2026-11-26T14:59:55+03:00",
        "capturedAt": "2026-11-26T15:00:00+03:00",
        "rawMaterialScope": "141+320",
        "rawMaterials": [],
        "productStocks": [],
        "workOrders": [
            {
                "uretimNo": "320-2600734",
                "product": "R902745116",
                "targetQty": 2010,
                "orderDate": "2026-11-22",
                "orderStatus": 2,
                "currentStage": "gkm-completed",
                "turningMachineCode": "210",
                "turningMachineName": "1-CITIZEN (Cincom)",
                "turningErpCode": "01-16-02-002",
                "turningProducedQty": 2010,
                "turningLastRunAt": "2026-11-24T12:00:00+03:00",
                "stages": [
                    {
                        "isemriNo": "IE-040",
                        "version": "040",
                        "workCenterCode": "040",
                        "workCenterName": "DELME",
                        "targetQty": 2010,
                        "producedQty": 2010,
                        "scrapQty": 0,
                        "opStatus": 20,
                        "lastMachineCode": "310",
                        "lastMachineName": "TBT SL250-4 SELSA",
                        "lastErpCode": "01-16-09-003",
                        "lastRunAt": "2026-11-25T16:00:00+03:00",
                        "lastShift": "V2",
                    },
                    {
                        "isemriNo": "IE-060",
                        "version": "060",
                        "workCenterCode": "060",
                        "workCenterName": "ÇAPAK ALMA",
                        "targetQty": 2010,
                        "producedQty": 2010,
                        "scrapQty": 0,
                        "opStatus": 20,
                        "lastMachineCode": "410",
                        "lastMachineName": "1.İstasyon/ÇAPAK ALMA MAKİNESİ SELSA - 2",
                        "lastErpCode": "01-16-10-002",
                        "lastRunAt": "2026-11-26T09:00:00+03:00",
                        "lastShift": "V1",
                    },
                    {
                        "isemriNo": "IE-290",
                        "version": "290",
                        "workCenterCode": "290",
                        "workCenterName": "GÖZ KONTROL",
                        "targetQty": 2010,
                        "producedQty": 2007,
                        "scrapQty": 3,
                        "opStatus": 20,
                        "lastMachineCode": "510",
                        "lastMachineName": "GKM-1 TEKNOSKOP",
                        "lastErpCode": "01-21-16-001",
                        "lastRunAt": "2026-11-26T14:30:00+03:00",
                        "lastShift": "V2",
                    },
                ],
            }
        ],
        "catalog": {
            "products": [],
            "productCount": 0,
            "workCenters": [],
            "boms": [],
        },
        "summary": {
            "rawMaterialCount": 0,
            "productStockCount": 0,
            "activeWorkOrderCount": 1,
            "catalogProductCount": 0,
            "catalogWorkCenterCount": 0,
            "bomRowCount": 0,
            "snapshotDurationMs": 120,
        },
    }

    world = db.planning_state()
    cmd_payload = {
        "requestId": "w2-wip-cmd-1",
        "expectedBasis": _expected_basis(world["seed"]),
        "command": {
            "kind": "syncCpmWipLots",
            "args": [snapshot, [{"lotId": "wip-w2-1", "applyScrap": True}]],
        },
    }

    resp = wave_workspace.post("/api/production/commands", json=cmd_payload, headers=_headers("admin"))
    assert resp.status_code == 200, resp.text

    updated_seed = db.planning_state()["seed"]
    ready_lots = [row for row in updated_seed["wipLots"] if row["stage"] == "delivery-ready"]
    scrap_lots = [row for row in updated_seed["wipLots"] if row["stage"] == "scrapped"]
    assert len(ready_lots) == 1
    assert len(scrap_lots) == 1
    assert ready_lots[0]["availableQuantity"] == 2007
    assert scrap_lots[0]["scrappedQuantity"] == 3
    assert scrap_lots[0]["availableQuantity"] == 0
    assert ready_lots[0]["cpmProvenance"]["source"] == "cpm-auto"
    assert ready_lots[0]["cpmProvenance"]["previousManualEntry"]["value"] == "Delme bekliyor"
    movement_kinds = {m["kind"] for m in updated_seed.get("wipMovements", [])}
    assert "process-completed" in movement_kinds
    assert "scrapped" in movement_kinds


def test_phase1_pilot_scope_enforces_c01_c10_c13_and_blocks_wip_and_filter_commands(
    wave_workspace: TestClient,
    monkeypatch: pytest.MonkeyPatch,
):
    """Default CPM_PILOT_MODE=phase-1 allows all Piston turning sync while rejecting WIP sync and Çubuk Filtre; phase-1-strict restricts to C-01/C-10/C-13."""
    world = db.planning_state()
    seed = deepcopy(world["seed"])
    prod = seed["products"][0]["product"]
    by_id = {m["id"]: m for m in seed["machines"]}
    for mid, wo in (("C-10", "320-2600884"), ("C-02", "320-2600748")):
        by_id[mid]["currentJob"] = {
            "workOrder": wo,
            "product": prod,
            "quantity": 2010,
            "originalQuantity": 2010,
            "remainingQuantity": 2010,
            "start": 46266,
            "end": 46269,
            "dailyRate": 700,
            "diameter": "Ø 19,8",
        }
    db.save_planning_state(
        seed,
        world["updatedAt"],
        mode="operational",
        can_manage_settings=True,
        flow_settings_version=1,
        route_placement_version=1,
        production_split_version=1,
        process_wait_settings_version=1,
        stock_planning_version=1,
        monthly_planning_version=1,
    )

    # 1. Default phase-1 allows both C-10 and C-02 turning sync in Piston (torna)
    basis_1 = _expected_basis(db.planning_state()["seed"])
    c10_resp = wave_workspace.post(
        "/api/production/commands",
        headers=_headers("operator"),
        json={
            "requestId": "pilot-c10-ok",
            "expectedBasis": basis_1,
            "command": {
                "kind": "syncCpmTurningProgress",
                "args": [
                    [
                        {
                            "machineId": "C-10",
                            "machineName": by_id["C-10"]["name"],
                            "product": prod,
                            "workOrder": "320-2600884",
                            "assignedQty": 2010,
                            "currentRemaining": 2010,
                            "nextRemaining": 986,
                            "cpmProducedQty": 1024,
                            "cpmCapturedAt": "2026-11-30T15:00:00+03:00",
                            "nextProvenance": {
                                "source": "cpm-auto",
                                "cpmCapturedAt": "2026-11-30T15:00:00+03:00",
                                "cpmValue": 986,
                            },
                        }
                    ]
                ],
            },
        },
    )
    assert c10_resp.status_code == 200, c10_resp.text

    basis_2 = _expected_basis(db.planning_state()["seed"])
    c02_ok_resp = wave_workspace.post(
        "/api/production/commands",
        headers=_headers("operator"),
        json={
            "requestId": "pilot-c02-ok",
            "expectedBasis": basis_2,
            "command": {
                "kind": "syncCpmTurningProgress",
                "args": [
                    [
                        {
                            "machineId": "C-02",
                            "machineName": by_id["C-02"]["name"],
                            "product": prod,
                            "workOrder": "320-2600748",
                            "assignedQty": 2010,
                            "currentRemaining": 2010,
                            "nextRemaining": 639,
                            "cpmProducedQty": 1371,
                            "cpmCapturedAt": "2026-11-30T15:00:00+03:00",
                            "nextProvenance": {
                                "source": "cpm-auto",
                                "cpmCapturedAt": "2026-11-30T15:00:00+03:00",
                                "cpmValue": 639,
                            },
                        }
                    ]
                ],
            },
        },
    )
    assert c02_ok_resp.status_code == 200, c02_ok_resp.text
    after_ok = {m["id"]: m for m in db.planning_state()["seed"]["machines"]}
    assert after_ok["C-02"]["currentJob"]["remainingQuantity"] == 639
    assert after_ok["C-10"]["currentJob"]["remainingQuantity"] == 986

    # 2. Strict phase-1-strict rejects non-pilot machine C-02 with 422
    monkeypatch.setenv("CPM_PILOT_MODE", "phase-1-strict")
    basis_3 = _expected_basis(db.planning_state()["seed"])
    c02_strict_deny = wave_workspace.post(
        "/api/production/commands",
        headers=_headers("operator"),
        json={
            "requestId": "pilot-c02-strict-deny",
            "expectedBasis": basis_3,
            "command": {
                "kind": "syncCpmTurningProgress",
                "args": [
                    [
                        {
                            "machineId": "C-02",
                            "machineName": by_id["C-02"]["name"],
                            "product": prod,
                            "workOrder": "320-2600748",
                            "assignedQty": 2010,
                            "currentRemaining": 639,
                            "nextRemaining": 500,
                            "cpmProducedQty": 1510,
                            "cpmCapturedAt": "2026-11-30T16:00:00+03:00",
                            "nextProvenance": {
                                "source": "cpm-auto",
                                "cpmCapturedAt": "2026-11-30T16:00:00+03:00",
                                "cpmValue": 500,
                            },
                        }
                    ]
                ],
            },
        },
    )
    assert c02_strict_deny.status_code == 422
    assert "C-01, C-10 ve C-13" in c02_strict_deny.text

    # 3. syncCpmWipLots is rejected in strict mode (and cubuk-filtre) with 422
    wip_strict_deny = wave_workspace.post(
        "/api/production/commands",
        headers=_headers("admin"),
        json={
            "requestId": "pilot-wip-strict-deny",
            "expectedBasis": basis_3,
            "command": {"kind": "syncCpmWipLots", "args": [{}, []]},
        },
    )
    assert wip_strict_deny.status_code == 422
    assert "Faz 1 CPM pilot" in wip_strict_deny.text
    monkeypatch.delenv("CPM_PILOT_MODE", raising=False)

    # 4. syncCpmSharedChargeCompletions is rejected in Phase 1 pilot with 422
    sc_deny = wave_workspace.post(
        "/api/production/commands",
        headers=_headers("admin"),
        json={
            "requestId": "pilot-sc-deny",
            "expectedBasis": basis_3,
            "command": {"kind": "syncCpmSharedChargeCompletions", "args": [[]]},
        },
    )
    assert sc_deny.status_code == 422
    assert "Faz 1 CPM pilot" in sc_deny.text


def test_production_command_payload_limit_allows_compacted_cpm_and_blocks_oversized():
    """Compacted syncCpmWipLots (~280 KB) must pass bounded_command (<=1 MiB); >1 MiB must still fail."""
    from pydantic import ValidationError
    from app.main import ProductionCommandRequest

    basis = "a" * 64
    # ~280 KB compacted syncCpmWipLots payload (previously rejected by 128 KiB limit)
    medium_payload = {
        "requestId": "cmd-size-medium",
        "expectedBasis": basis,
        "command": {
            "kind": "syncCpmWipLots",
            "args": [{"workOrders": [{"uretimNo": f"320-{i:07d}", "pad": "x" * 2200} for i in range(120)]}, []],
        },
    }
    parsed = ProductionCommandRequest.model_validate(medium_payload)
    assert parsed.command["kind"] == "syncCpmWipLots"

    # >1 MiB uncompacted payload must remain rejected with Turkish error
    oversized_payload = {
        "requestId": "cmd-size-oversized",
        "expectedBasis": basis,
        "command": {
            "kind": "syncCpmWipLots",
            "args": [{"blob": "x" * (1024 * 1024 + 1024)}, []],
        },
    }
    with pytest.raises(ValidationError, match="Üretim komutu boyutu sınırı aşıldı"):
        ProductionCommandRequest.model_validate(oversized_payload)
