from __future__ import annotations

from types import SimpleNamespace
import pytest
from fastapi.testclient import TestClient

from app import database as db
from app import production_area as area_mod
from app.auth import create_test_session
from app.config import settings
from app.main import app
from app.piston_controls import assert_pasif_transition
from app.production_area import production_area


def _auth_header(role: str) -> dict[str, str]:
    token = create_test_session(settings.admin_password, role)  # type: ignore[arg-type]
    return {"Authorization": f"Bearer {token}"}


def test_area_roles_admin_crud_and_server_readonly_enforcement(tmp_path, monkeypatch):
    db_path = tmp_path / "app.sqlite"
    filter_db = tmp_path / "app-cubuk-filtre.sqlite"
    fake_settings = SimpleNamespace(
        database_path=db_path,
        upload_dir=tmp_path / "uploads",
        enable_filter_production=True,
        app_env="test",
    )
    monkeypatch.setattr(db, "settings", fake_settings)
    monkeypatch.setattr(area_mod, "settings", fake_settings)
    db.init_database()
    token = production_area.set("cubuk-filtre")
    try:
        db.init_database()
    finally:
        production_area.reset(token)
    assert filter_db.exists()

    with TestClient(app) as client:
        admin_h = _auth_header("admin")
        op_h = _auth_header("operator")

        # Non-admin cannot read or update area role overrides.
        assert client.get("/api/admin/area-roles", headers=op_h).status_code == 403
        assert client.put(
            "/api/admin/area-roles",
            headers=op_h,
            json={"email": "operator@example.com", "area": "cubuk-filtre", "role": "readonly"},
        ).status_code == 403

        def assign(assignment):
            response = client.put("/api/admin/area-roles", headers=admin_h,
                                  json={"email": "operator@example.com", "assignment": assignment})
            assert response.status_code == 200, response.text
            return response.json()["items"]

        def access(headers):
            return client.get("/api/me", headers=headers).json()

        piston = {"torna": "planner", "cubuk-filtre": "viewer"}
        filtr = {"torna": "viewer", "cubuk-filtre": "planner"}
        viewers = dict.fromkeys(piston, "viewer")
        assert access(op_h)["areaRoles"] == piston
        assert access(_auth_header("planner"))["areaRoles"] == piston
        assert access(_auth_header("viewer"))["areaRoles"] == viewers
        assert access(admin_h)["areaRoles"] == dict.fromkeys(piston, "admin")
        assert assign("torna")[0]["roles"] == piston
        assert client.get("/api/admin/area-roles", headers=admin_h).json()["items"][0]["roles"] == piston
        me_filter = access({**op_h, "X-Production-Area": "cubuk-filtre"})
        assert me_filter["role"] == "viewer" and me_filter["readOnly"]
        assert me_filter["readOnlyAreas"] == ["cubuk-filtre"]
        assert access(op_h)["readOnly"] is False

        # Read-only user can still read cubuk-filtre state, but every write is rejected with 403.
        assert client.get("/api/planning-state", headers={**op_h, "X-Production-Area": "cubuk-filtre"}).status_code == 200
        patch_res = client.patch(
            "/api/planning-state",
            headers={**op_h, "X-Production-Area": "cubuk-filtre"},
            json={"expectedUpdatedAt": "2026-11-30T00:00:00Z", "delta": {"set": {}}, "baseHash": "0" * 64, "transactionId": "tx-ro-1"},
        )
        assert patch_res.status_code == 403
        assert "salt okunur" in patch_res.json()["detail"].lower()

        cmd_res = client.post(
            "/api/production/commands",
            headers={**op_h, "X-Production-Area": "cubuk-filtre"},
            json={"requestId": "req-ro-1", "expectedBasis": "0" * 64, "command": {"kind": "saveJourneyNote", "args": []}},
        )
        assert cmd_res.status_code == 403

        draft_res = client.post(
            "/api/scenarios/from-world",
            headers={**op_h, "X-Production-Area": "cubuk-filtre"},
            json={"id": "sc-ro-1", "name": "Blocked Draft", "requestId": "req-ro-2", "worldRevision": "rev", "delta": {}},
        )
        assert draft_res.status_code == 403

        for assignment, expected in [("cubuk-filtre", filtr), ("viewer", viewers), ("default", piston)]:
            assign(assignment)
            assert access(op_h)["areaRoles"] == expected
            for area, role in expected.items():
                h = {**op_h, "X-Production-Area": area, "X-Role": "admin"}
                assert access(h)["role"] == role
                assert client.get("/api/planning-state", headers=h).status_code == 200
                response = client.post("/api/feedbacks", headers=h, json={"body": "Check permission"})
                assert response.status_code == (201 if role == "planner" else 403)
                assert client.get("/api/admin/area-roles", headers=h).status_code == 403
        assert client.put("/api/admin/area-roles", headers=admin_h,
                          json={"email": "operator@example.com", "assignment": "admin"}).status_code == 422
        assert access(op_h)["areaRoles"] == piston
        for area in piston:
            h = {**_auth_header("viewer"), "X-Production-Area": area}
            for method, path in [("PUT", "planning-state"), ("POST", "production/commands"),
                                 ("POST", "scenarios/from-world"), ("POST", "scenarios/demo/publish"),
                                 ("PATCH", "feedbacks/demo"), ("DELETE", "attachments/demo"),
                                 ("POST", "app-updates/demo/seen"), ("POST", "type-requests"),
                                 ("POST", "parameter-sheet/import"), ("POST", "cpm/refresh-request")]:
                assert client.request(method, "/api/" + path, headers=h).status_code == 403, path

        assign("cubuk-filtre")
        with db.connection(shared=True) as conn:
            conn.execute("CREATE TRIGGER reject_second BEFORE INSERT ON app_user_area_roles "
                         "WHEN NEW.area='cubuk-filtre' BEGIN SELECT RAISE(ABORT, 'second row'); END")
        import sqlite3
        with pytest.raises(sqlite3.IntegrityError, match="second row"):
            assign("torna")
        assert access(op_h)["areaRoles"] == filtr


def test_assert_pasif_transition_checks_parallel_allocations():
    base = {
        "products": [],
        "manualBatches": [{"id": "b1", "product": "F.00V.C15.100", "machineId": "L-01", "status": "planned"}],
        "processMasterData": {
            "products": [
                {
                    "product": "F.00V.C15.100",
                    "processes": [
                        {"process": "milling", "resourcePriority": ["M-01", "M-02"], "inactiveResourceIds": []}
                    ],
                }
            ]
        },
        "processOperationOverrides": [
            {
                "batchId": "b1",
                "process": "milling",
                "resourceId": "M-01",
                "routeMode": "manual",
                "sourceProduct": "F.00V.C15.100",
                "parallelAllocations": [
                    {"id": "b1:milling:M-01", "resourceId": "M-01", "quantity": 4000, "requestedStart": 46300},
                    {"id": "b1:milling:M-02", "resourceId": "M-02", "quantity": 4000, "requestedStart": 46300},
                ],
            }
        ],
    }
    after_undecided = {
        **base,
        "processMasterData": {
            "products": [
                {
                    "product": "F.00V.C15.100",
                    "processes": [
                        {"process": "milling", "resourcePriority": ["M-01", "M-02"], "inactiveResourceIds": ["M-02"]}
                    ],
                }
            ]
        },
    }
    with pytest.raises(ValueError, match="karar gerekiyor"):
        assert_pasif_transition(base, after_undecided)

    after_released = {
        **after_undecided,
        "processOperationOverrides": [
            {
                "batchId": "b1",
                "process": "milling",
                "resourceId": "M-02",
                "routeMode": "automatic",
                "sourceProduct": "F.00V.C15.100",
            }
        ],
    }
    assert_pasif_transition(base, after_released)
