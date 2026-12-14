import copy
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.config import settings
from app import database
from app.auth import create_test_session
from app.production_area import production_area
from app.ravi.tools import Inspect, inspect_state


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setitem(settings.__dict__, "database_path", tmp_path / "staging.sqlite")
    monkeypatch.setitem(settings.__dict__, "upload_dir", tmp_path / "uploads")
    with TestClient(app) as client:
        yield client


def headers(area="torna", role="admin"):
    return {"Authorization": f"Bearer {create_test_session(settings.admin_password, role)}", "X-Production-Area": area}


def seed(area, quantity):
    return {"productionArea": area, "orders": [{"id": "same-order", "product": "same-product", "quantity": quantity, "dueDate": "2026-10-01"}], "products": [], "machines": [], "preferences": []}


def save(client, area, quantity, version=""):
    return client.put("/api/planning-state", headers=headers(area), json={"seed": seed(area, quantity), "expectedUpdatedAt": version})


def test_cf_p01_separate_plans_orders_versions_history_and_scenarios(client):
    first = save(client, "torna", 480)
    assert first.status_code == 200, first.text
    original = client.get("/api/planning-state", headers=headers()).json()
    created = save(client, "cubuk-filtre", 16000)
    assert created.status_code == 200, created.text
    assert created.headers["x-production-area"] == "cubuk-filtre"
    assert client.get("/api/planning-state", headers=headers()).json() == original
    assert client.get("/api/planning-state", headers=headers("cubuk-filtre")).json()["seed"]["orders"][0]["quantity"] == 16000
    for area in ["torna", "cubuk-filtre"]:
        payload = {"id": "same-scenario", "name": area, "createdAt": "2026-09-22T12:00:00Z", "notes": "", "seed": seed(area, 480 if area == "torna" else 16000), "result": {"batches": [], "summary": {}}}
        assert client.post("/api/scenarios", headers=headers(area), json=payload).status_code == 201
        assert client.get("/api/scenarios/same-scenario", headers=headers(area)).json()["name"] == area
        assert len(client.get("/api/planning-state/history", headers=headers(area)).json()) == 1
    deleted = client.delete("/api/scenarios/same-scenario?revision=1", headers=headers("cubuk-filtre"))
    assert deleted.status_code == 200
    assert client.get("/api/scenarios/same-scenario", headers=headers()).status_code == 200
    assert save(client, "cubuk-filtre", 16001, original["updatedAt"]).status_code == 409
    assert client.get("/api/planning-state", headers=headers()).json() == original


def test_cf_p02_wrong_area_and_legacy_payload_rejected_before_write(client):
    for selected, incoming in [("cubuk-filtre", "torna"), ("torna", "cubuk-filtre")]:
        response = client.put("/api/planning-state", headers=headers(selected), json={"seed": seed(incoming, 10), "expectedUpdatedAt": ""})
        assert response.status_code == 422, response.text
        payload = {"id": "bad", "name": "bad", "createdAt": "2026-09-22", "seed": seed(incoming, 10), "result": {}}
        assert client.post("/api/scenarios", headers=headers(selected), json=payload).status_code == 400
        assert client.get("/api/planning-state", headers=headers(selected)).json() is None
    assert client.get("/api/planning-state", headers=headers("../production")).status_code == 400
    assert client.post("/api/production-sync/pull", headers=headers("cubuk-filtre")).status_code == 403
    assert client.get("/api/planning-state", headers={"X-Production-Area": "cubuk-filtre"}).status_code == 401


def test_cf_p03_request_scope_is_concurrent_and_roles_remain_server_owned(client):
    assert save(client, "torna", 480).status_code == 200
    assert save(client, "cubuk-filtre", 16000).status_code == 200
    def read(area):
        return client.get("/api/planning-state", headers=headers(area)).json()["seed"]["orders"][0]["quantity"]
    areas = ["torna", "cubuk-filtre"] * 10
    with ThreadPoolExecutor(max_workers=4) as executor:
        assert list(executor.map(read, areas)) == [480, 16000] * 10
    assert production_area.get() == "torna"
    assert client.get("/api/me", headers=headers("cubuk-filtre", "user")).json()["role"] == "viewer"
    assert client.get("/api/me", headers=headers("cubuk-filtre", "operator")).json()["role"] == "viewer"
    response = client.put("/api/planning-state", headers=headers("cubuk-filtre", "user"), json={"seed": {**seed("cubuk-filtre", 16000), "holidays": [{"serial": 47000}]}, "expectedUpdatedAt": client.get("/api/planning-state", headers=headers("cubuk-filtre")).json()["updatedAt"]})
    assert response.status_code == 403


def test_cf_p04_production_environment_does_not_expose_filter_area(client, monkeypatch):
    monkeypatch.setitem(settings.__dict__, "app_env", "production")
    monkeypatch.setitem(settings.__dict__, "enable_filter_production", False)
    assert client.get("/api/planning-state", headers=headers("cubuk-filtre")).status_code == 400
    assert client.get("/api/planning-state", headers=headers()).status_code == 200


def test_cf_r01_ravi_reads_selected_area_and_offers_only_its_navigation(client):
    from app.ravi import knowledge
    assert save(client, "torna", 480).status_code == 200
    assert save(client, "cubuk-filtre", 16000).status_code == 200
    for area, expected in [("torna", 480), ("cubuk-filtre", 16000)]:
        token = production_area.set(area)
        try:
            result = inspect_state(database.planning_state(), Inspect(collection="summary"))
            assert result["productionArea"] == area
            assert result["orderQuantity"] == expected
            targets = [t["id"] for t in knowledge.navigation_targets(False)]
            assert ("filter-production-data" in targets) == (area == "cubuk-filtre")
            assert ("daily-order-import" in targets) == (area == "cubuk-filtre")
            assert ("cnc-delivery-export" in targets) == (area == "torna")
            assert ("new-product-type" in targets) == (area == "torna")
            assert "type-requests" in targets
            assert "settings" not in targets
        finally:
            production_area.reset(token)


@pytest.mark.parametrize("process,label", [("gtm","GTM"),("diameter-grinding","Çap Taşlama"),("form-grinding","Form Taşlama"),("measuring","Ölçme"),("milling","Freze"),("final-inspection","Final Kontrol"),("filter-visual","Göz Kontrol")])
def test_cf_e01_each_new_process_can_download_an_actual_excel_response(client, process, label):
    from io import BytesIO
    from openpyxl import load_workbook
    payload = {"generatedAt":"2026-09-22T12:00:00Z","planState":"empty","dirty":False,"selectedProcess":process,
        "summary":dict.fromkeys(["demand","planned","plannedBatchCount","unplannedBatchCount","activeMachineCount","machineCount","machinesWithWorkCount","plannedMachineCount"],0),
        "machines":[],"operationPlans":[{"process":process,"label":label,"totalQuantity":0,"totalJobCount":0,"resources":[]}],"findings":[]}
    response = client.post('/api/general-overview/export',headers=headers('cubuk-filtre'),json=payload)
    assert response.status_code == 200, response.text
    assert response.headers['content-disposition'].isascii()
    assert load_workbook(BytesIO(response.content)).sheetnames


def test_cf_e02_material_export_uses_product_scrap_once_and_retains_legacy_fallback():
    from decimal import Decimal
    from app.overview_export import _material_amounts
    row={"quantity":16000,"unitWeightGrams":3.33,"scrapPercent":2.4}
    assert _material_amounts(row, 99)[2] == Decimal('54.55872')
    assert _material_amounts({**row,"scrapPercent":None}, 2)[2] == Decimal('54.3456')


def test_cf_p05_production_filter_requires_explicit_enable_and_keeps_piston_identity(client, monkeypatch):
    assert save(client, "torna", 480).status_code == 200
    assert save(client, "cubuk-filtre", 16000).status_code == 200
    monkeypatch.setitem(settings.__dict__, "app_env", "production")
    monkeypatch.setitem(settings.__dict__, "enable_filter_production", False)
    assert client.get("/api/me", headers=headers()).json()["availableAreas"] == ["torna"]
    before = client.get("/api/planning-state", headers=headers()).json()
    assert save(client, "cubuk-filtre", 16001).status_code == 400
    monkeypatch.setitem(settings.__dict__, "enable_filter_production", True)
    assert client.get("/api/me", headers=headers()).json()["availableAreas"] == ["torna"], "A flag alone cannot expose an unverified Filter opening."
    assert client.get("/api/planning-state", headers=headers("cubuk-filtre")).status_code == 400
    assert client.get("/api/planning-state", headers=headers()).json() == before


def test_cf_b5_old_feedback_comments_attachments_and_updates_are_shared_once(tmp_path, monkeypatch):
    import json
    from app import request_receipts

    monkeypatch.setitem(settings.__dict__, "database_path", tmp_path / "platform.sqlite")
    monkeypatch.setitem(settings.__dict__, "upload_dir", tmp_path / "uploads")
    stamp = "2026-11-02T09:00:00Z"
    database.init_database()
    with database.connection() as db:
        db.execute("INSERT INTO app_updates VALUES(?,?,?,?,NULL)", ("torna-news", "Torna duyurusu", json.dumps(["Kayıtlı"]), stamp))
    token = production_area.set("cubuk-filtre")
    try:
        database.init_database()
        with database.connection() as db:
            db.execute("INSERT INTO app_updates VALUES(?,?,?,?,?)", ("filter-news", "Eski duyuru", json.dumps(["Kayıtlı"]), stamp, stamp))
            db.execute("INSERT INTO feedbacks(id,author_id,author_name,body,created_at,updated_at) VALUES(?,?,?,?,?,?)",
                       ("filter-feedback", "old-author", "Test", "Eski geri bildirim", stamp, stamp))
            db.execute("INSERT INTO feedback_comments VALUES(?,?,?,?,?,?,?)", ("old-comment", "filter-feedback", "old-author", "Test", "Eski yorum", stamp, stamp))
            db.execute("INSERT INTO feedback_attachments VALUES(?,?,?,?,?,?,?,?,?)",
                       ("old-attachment", "filter-feedback", "old-author", "document", "test.txt", "text/plain", 4, "old-test.txt", stamp))
            request_receipts.record(db, "old-author", "feedback", "prior-request", {"body": "Eski geri bildirim"}, {"id": "filter-feedback"})
    finally:
        production_area.reset(token)
    (settings.upload_dir / "old-test.txt").write_text("test")

    with TestClient(app) as client:
        for area in ("torna", "cubuk-filtre"):
            responses = client.get("/api/app-updates", headers=headers(area)).json()
            assert {row["id"] for row in responses} == {"torna-news", "filter-news"}
        # Legacy cubuk-filtre feedback migrates cleanly into cubuk-filtre only, keeping comments and attachments intact.
        assert client.get("/api/feedbacks", headers=headers("torna")).json() == []
        cf_feedback = client.get("/api/feedbacks", headers=headers("cubuk-filtre")).json()
        assert len(cf_feedback) == 1
        assert cf_feedback[0]["id"] == "filter-feedback"
        assert cf_feedback[0]["production_area"] == "cubuk-filtre"
        assert cf_feedback[0]["comments"][0]["body"] == "Eski yorum"
        assert client.get(cf_feedback[0]["attachments"][0]["url"], headers=headers("cubuk-filtre")).content == b"test"
        assert client.get(cf_feedback[0]["attachments"][0]["url"], headers=headers("torna")).status_code == 404
        assert client.patch("/api/feedbacks/filter-feedback", headers=headers("torna"), json={"body": "Yanlış alan"}).status_code == 404
        edited = client.patch("/api/feedbacks/filter-feedback", headers=headers("cubuk-filtre"), json={"body": "ÇF güncel kayıt"})
        assert edited.status_code == 200
        assert client.get("/api/feedbacks", headers=headers("cubuk-filtre")).json()[0]["body"] == "ÇF güncel kayıt"
        assert client.delete("/api/app-updates/filter-news", headers=headers()).status_code == 200
        new_cf = client.post("/api/feedbacks", headers=headers("cubuk-filtre"), json={"body": "Yeni ÇF kaydı", "priority": 2})
        assert new_cf.status_code == 201
        assert new_cf.json()["production_area"] == "cubuk-filtre"
        new_torna = client.post("/api/feedbacks", headers=headers("torna"), json={"body": "Yeni Piston kaydı", "priority": 1})
        assert new_torna.status_code == 201
        assert new_torna.json()["production_area"] == "torna"
        with database.connection(shared=True) as db:
            assert request_receipts.replay(db, "old-author", "feedback", "prior-request", {"body": "Eski geri bildirim"}) == {"id": "filter-feedback"}

    with TestClient(app) as client:
        assert [row["id"] for row in client.get("/api/app-updates", headers=headers()).json()] == ["torna-news"]
        assert [row["body"] for row in client.get("/api/feedbacks", headers=headers("torna")).json()] == ["Yeni Piston kaydı"]
        assert len(client.get("/api/feedbacks", headers=headers("cubuk-filtre")).json()) == 2
        token = production_area.set("cubuk-filtre")
        try:
            with database.connection() as db:
                assert database.feedback_record(db, "filter-feedback")["body"] == "Eski geri bildirim"
        finally:
            production_area.reset(token)


def test_fb11_feedback_area_isolation_and_historical_backfill_migration(tmp_path, monkeypatch):
    import sqlite3

    monkeypatch.setitem(settings.__dict__, "database_path", tmp_path / "staging.sqlite")
    monkeypatch.setitem(settings.__dict__, "upload_dir", tmp_path / "uploads")
    stamp = "2026-12-12T10:00:00Z"

    # Simulate an existing pre-migration shared DB (no production_area column, shared-feedback-and-updates-v1 already applied)
    # and a legacy cubuk-filtre DB containing an older feedback ID.
    cf_path = database.area_database_path(settings.database_path, "cubuk-filtre")
    cf_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(cf_path) as cf_db:
        cf_db.execute("""
            CREATE TABLE feedbacks (
              id TEXT PRIMARY KEY, author_id TEXT NOT NULL, author_name TEXT NOT NULL,
              page_path TEXT NOT NULL DEFAULT '', body TEXT NOT NULL,
              status TEXT NOT NULL DEFAULT 'active', priority INTEGER NOT NULL DEFAULT 2,
              created_at TEXT NOT NULL, updated_at TEXT NOT NULL, resolved_at TEXT, canceled_at TEXT
            )
        """)
        cf_db.execute(
            "INSERT INTO feedbacks(id,author_id,author_name,body,created_at,updated_at) VALUES(?,?,?,?,?,?)",
            ("legacy-cf-db-id", "u1", "Op", "Eski DB kaydı", stamp, stamp),
        )
        cf_db.commit()

    with sqlite3.connect(settings.database_path) as shared_db:
        shared_db.executescript("""
            CREATE TABLE platform_migrations (id TEXT PRIMARY KEY);
            INSERT INTO platform_migrations(id) VALUES ('shared-feedback-and-updates-v1');
            CREATE TABLE feedbacks (
              id TEXT PRIMARY KEY, author_id TEXT NOT NULL, author_name TEXT NOT NULL,
              page_path TEXT NOT NULL DEFAULT '', body TEXT NOT NULL,
              status TEXT NOT NULL DEFAULT 'active', priority INTEGER NOT NULL DEFAULT 2,
              created_at TEXT NOT NULL, updated_at TEXT NOT NULL, resolved_at TEXT, canceled_at TEXT
            );
        """)
        rows = [
            ("piston-1", "u1", "Op", "Piston tezgah sırası", stamp, stamp),
            ("legacy-cf-db-id", "u1", "Op", "Eski DB kaydı", stamp, stamp),
            ("cf-newline", "u1", "Op", "ÇF\nKaynak satırları", stamp, stamp),
            ("cf-space", "u1", "Op", "ÇF şablon adı", stamp, stamp),
            ("cf-full", "u1", "Op", "Çubuk Filtre taslak hatası", stamp, stamp),
            ("4567c996-d4c3-4f70-82c4-2e42df13480c", "u1", "Op", "Tarihsel kayıt", stamp, stamp),
        ]
        shared_db.executemany(
            "INSERT INTO feedbacks(id,author_id,author_name,body,created_at,updated_at) VALUES(?,?,?,?,?,?)",
            rows,
        )
        shared_db.commit()

    with TestClient(app) as client:
        torna_ids = {row["id"] for row in client.get("/api/feedbacks", headers=headers("torna")).json()}
        cf_ids = {row["id"] for row in client.get("/api/feedbacks", headers=headers("cubuk-filtre")).json()}
        assert torna_ids == {"piston-1"}
        assert cf_ids == {
            "legacy-cf-db-id",
            "cf-newline",
            "cf-space",
            "cf-full",
            "4567c996-d4c3-4f70-82c4-2e42df13480c",
        }

        # Cross-area comments and attachments are strictly isolated.
        added_comment = client.post("/api/feedbacks/piston-1/comments", headers=headers("torna"), json={"body": "Piston yorumu"})
        assert added_comment.status_code == 201
        comment_id = added_comment.json()["comments"][0]["id"]
        assert client.post("/api/feedbacks/piston-1/comments", headers=headers("cubuk-filtre"), json={"body": "Yasak"}).status_code == 404
        assert client.patch(f"/api/comments/{comment_id}", headers=headers("cubuk-filtre"), json={"body": "Yasak"}).status_code == 404

        uploaded = client.post(
            "/api/feedbacks/piston-1/attachments",
            headers=headers("torna"),
            files=[("files", ("not.txt", b"hello", "text/plain"))],
        )
        assert uploaded.status_code == 201
        att_id = uploaded.json()["attachments"][0]["id"]
        assert client.post(
            "/api/feedbacks/piston-1/attachments",
            headers=headers("cubuk-filtre"),
            files=[("files", ("bad.txt", b"x", "text/plain"))],
        ).status_code == 404
        assert client.get(f"/api/attachments/{att_id}/content", headers=headers("cubuk-filtre")).status_code == 404
        assert client.delete(f"/api/attachments/{att_id}", headers=headers("cubuk-filtre")).status_code == 404
        assert client.get(f"/api/attachments/{att_id}/content", headers=headers("torna")).content == b"hello"
        assert client.delete(f"/api/attachments/{att_id}", headers=headers("torna")).status_code == 200

        # Idempotency: a new Piston feedback starting with 'ÇF ' after migration stays in torna across init_database().
        post_mig = client.post("/api/feedbacks", headers=headers("torna"), json={"body": "ÇF referansı olan Piston notu"})
        assert post_mig.status_code == 201
        database.init_database()
        assert post_mig.json()["id"] in {row["id"] for row in client.get("/api/feedbacks", headers=headers("torna")).json()}
        assert post_mig.json()["id"] not in {row["id"] for row in client.get("/api/feedbacks", headers=headers("cubuk-filtre")).json()}


@pytest.mark.parametrize("assigned,other", [("torna", "cubuk-filtre"), ("cubuk-filtre", "torna")])
def test_only_the_assigned_planner_can_change_an_order_and_keep_it_after_reload(client, assigned, other):
    for area in (assigned, other):
        assert save(client, area, 480).status_code == 200
    assignment = {"email": "viewer@example.com", "assignment": assigned}
    assert client.put("/api/admin/area-roles", headers=headers(), json=assignment).status_code == 200
    for area in (other, assigned):
        session = headers(area, "viewer")
        current = client.get("/api/planning-state", headers=session).json()
        candidate = copy.deepcopy(current["seed"])
        candidate["orders"][0]["quantity"] = 500
        body = {"seed": candidate, "expectedUpdatedAt": current["updatedAt"]}
        result = client.put("/api/planning-state", headers=session, json=body)
        if area == other:
            assert result.status_code == 403
            assert client.get("/api/planning-state", headers=headers(area)).json() == current
        else:
            assert result.status_code == 200, result.text
    database.init_database()
    for area, expected in ((assigned, 500), (other, 480)):
        assert client.get("/api/planning-state", headers=headers(area, "viewer")).json()["seed"]["orders"][0]["quantity"] == expected

def test_feedback_area_v2_corrects_only_the_old_misclassification(client):
    wrong_id = "af114ca8-0d32-437a-bff8-0bfd54e58ffd"
    with database.connection(shared=True) as db:
        db.execute("DELETE FROM platform_migrations WHERE id = 'feedback-production-area-v2'")
        db.executemany(
            "INSERT INTO feedbacks(id,author_id,author_name,body,created_at,updated_at,production_area) "
            "VALUES(?,?,?,?,?,?,?)",
            [(key, "user", "user", body, "2026-12-11", "2026-12-11", area) for key, body, area in [
                (wrong_id, "Torna", "cubuk-filtre"), ("other", "Torna", "cubuk-filtre"),
                ("new", "ÇF referansı", "torna"),
            ]],
        )
    database.migrate_feedback_production_area()
    database.migrate_feedback_production_area()
    with database.connection(shared=True) as db:
        assert dict(db.execute("SELECT id, production_area FROM feedbacks")) == {
            wrong_id: "torna", "other": "cubuk-filtre", "new": "torna",
        }
