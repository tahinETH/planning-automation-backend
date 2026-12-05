from __future__ import annotations

import json
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from app import database, main, production_area as area_module
from app.auth import CurrentUser, current_user
from app.config import BASE_DIR, settings


def _write_seed(path, payload):
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _sample_entries():
    return [
        {
            "id": "2026-12-05-gunluk-teslimat-plani",
            "title": "Günlük teslimat planı indirilebilir hale geldi",
            "bullets": [
                "Siparişler ekranındaki Teslimat planını indir penceresine Günlük dönem görünümü eklendi. "
                "Planlama yöneticisi artık dönem içindeki her iş günü için ayrı teslimat sütunu alabilir."
            ],
            "created_at": "2026-12-05T12:00:00Z",
        },
        {
            "id": "2026-12-05-kucuk-iyilestirmeler",
            "title": "Küçük iyileştirmeler ve düzeltmeler",
            "bullets": [
                "Planlama ekranındaki Planı sığdır düğmesi araç çubuğuna taşındı ve tek tıkla tüm şarjları gösterir.",
                "Tezgahlar ekranında aktif iş tamamlanırken girilen adet uyarısı sadeleştirildi.",
            ],
            "created_at": "2026-12-05T11:59:00Z",
        },
    ]


def test_shipped_app_updates_catalog_is_valid():
    entries = database.load_shipped_app_updates(BASE_DIR / "data" / "app-updates.json")
    assert isinstance(entries, list)


@pytest.mark.parametrize(
    "payload",
    [
        {"not": "a-list"},
        [{"id": "Invalid_ID", "title": "Başlık", "bullets": ["Madde"], "created_at": "2026-12-05T10:00:00Z"}],
        [{"id": "ab", "title": "Başlık", "bullets": ["Madde"], "created_at": "2026-12-05T10:00:00Z"}],
        [
            {"id": "dup-id", "title": "Başlık 1", "bullets": ["Madde"], "created_at": "2026-12-05T10:00:00Z"},
            {"id": "dup-id", "title": "Başlık 2", "bullets": ["Madde"], "created_at": "2026-12-05T11:00:00Z"},
        ],
        [{"id": "valid-id", "title": "   ", "bullets": ["Madde"], "created_at": "2026-12-05T10:00:00Z"}],
        [{"id": "valid-id", "title": "x" * 181, "bullets": ["Madde"], "created_at": "2026-12-05T10:00:00Z"}],
        [{"id": "valid-id", "title": "Başlık", "bullets": [], "created_at": "2026-12-05T10:00:00Z"}],
        [{"id": "valid-id", "title": "Başlık", "bullets": ["Madde"] * 13, "created_at": "2026-12-05T10:00:00Z"}],
        [{"id": "valid-id", "title": "Başlık", "bullets": ["   "], "created_at": "2026-12-05T10:00:00Z"}],
        [{"id": "valid-id", "title": "Başlık", "bullets": ["x" * 501], "created_at": "2026-12-05T10:00:00Z"}],
        [{"id": "valid-id", "title": "Başlık", "bullets": ["Madde"], "created_at": "2026-12-05T10:00:00"}],
        [{"id": "valid-id", "title": "Başlık", "bullets": ["Madde"], "created_at": "gecersiz"}],
        [{"id": "valid-id", "title": "Başlık", "bullets": ["Madde"]}],
        [{"id": "valid-id", "title": "Başlık", "bullets": ["Madde"], "created_at": "2026-12-05T10:00:00Z", "extra": 1}],
    ],
)
def test_shipped_app_updates_validation_rejects_invalid_entries(tmp_path, payload):
    seed_file = tmp_path / "app-updates.json"
    _write_seed(seed_file, payload)
    with pytest.raises(ValueError):
        database.load_shipped_app_updates(seed_file)


def test_lifespan_seeds_updates_once_and_preserves_seen_edits_and_deletions(tmp_path, monkeypatch):
    seed_file = tmp_path / "app-updates.json"
    entries = _sample_entries()
    _write_seed(seed_file, entries)

    runtime_settings = replace(
        settings,
        app_env="development",
        enable_filter_production=False,
        database_path=tmp_path / "app.sqlite",
        upload_dir=tmp_path / "uploads",
        shipped_app_updates_path=seed_file,
    )
    monkeypatch.setattr(database, "settings", runtime_settings)
    monkeypatch.setattr(main, "settings", runtime_settings)
    monkeypatch.setattr(area_module, "settings", runtime_settings)

    main.app.dependency_overrides[current_user] = lambda: CurrentUser(
        id="admin-1",
        name="Yönetici",
        email="admin@example.com",
        role="admin",
    )
    try:
        with TestClient(main.app) as client:
            initial = client.get("/api/app-updates")
            assert initial.status_code == 200
            rows = initial.json()
            assert [row["id"] for row in rows] == [
                "2026-12-05-gunluk-teslimat-plani",
                "2026-12-05-kucuk-iyilestirmeler",
            ]
            assert all(row["seen_at"] is None for row in rows)

            seen_res = client.post("/api/app-updates/2026-12-05-gunluk-teslimat-plani/seen")
            assert seen_res.status_code == 200
            seen_at = seen_res.json()["seen_at"]
            assert seen_at is not None

            edited_res = client.patch(
                "/api/app-updates/2026-12-05-gunluk-teslimat-plani",
                json={
                    "title": "Günlük teslimat planı güncellendi",
                    "bullets": ["Teslimat planını indir penceresinde Günlük görünüm kullanılabilir."],
                },
            )
            assert edited_res.status_code == 200

            deleted_res = client.delete("/api/app-updates/2026-12-05-kucuk-iyilestirmeler")
            assert deleted_res.status_code == 200

        entries.insert(
            0,
            {
                "id": "2026-12-06-ortak-plan-uyarisi",
                "title": "Ortak plan yayın uyarısı eklendi",
                "bullets": ["Planı yayınla adımında sonraki proses seçimleri korunur."],
                "created_at": "2026-12-06T09:00:00Z",
            },
        )
        _write_seed(seed_file, entries)

        with TestClient(main.app) as client:
            after = client.get("/api/app-updates")
            assert after.status_code == 200
            rows = after.json()
            assert [row["id"] for row in rows] == [
                "2026-12-06-ortak-plan-uyarisi",
                "2026-12-05-gunluk-teslimat-plani",
            ]
            assert rows[0]["seen_at"] is None
            assert rows[1]["title"] == "Günlük teslimat planı güncellendi"
            assert rows[1]["bullets"] == ["Teslimat planını indir penceresinde Günlük görünüm kullanılabilir."]
            assert rows[1]["seen_at"] == seen_at
    finally:
        main.app.dependency_overrides.pop(current_user, None)


def test_lifespan_skips_shipped_updates_when_app_env_is_test(tmp_path, monkeypatch):
    seed_file = tmp_path / "app-updates.json"
    _write_seed(seed_file, _sample_entries())

    test_settings = replace(
        settings,
        app_env="test",
        enable_filter_production=False,
        database_path=tmp_path / "test-app.sqlite",
        upload_dir=tmp_path / "uploads",
        shipped_app_updates_path=seed_file,
    )
    monkeypatch.setattr(database, "settings", test_settings)
    monkeypatch.setattr(main, "settings", test_settings)
    monkeypatch.setattr(area_module, "settings", test_settings)

    with TestClient(main.app):
        assert database.all_app_updates() == []
