import os
from io import BytesIO

os.environ.setdefault("DATABASE_PATH", "/tmp/selsa-planlama-feedback-test.sqlite")
os.environ.setdefault("UPLOAD_DIR", "/tmp/selsa-planlama-feedback-uploads")
os.environ["ADMIN_PASSWORD"] = "test-password"
os.environ["APP_SESSION_SECRET"] = "test-session-secret-that-is-long-enough"

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app.main import app
from app.production_archive_export import build_production_archive_workbook


def archive_payload():
    return {
        "generatedAt": "2026-08-07T09:00:00Z",
        "status": "semi-finished",
        "eventDateLabel": "Tamamlanma",
        "filtered": True,
        "totalAvailable": 4,
        "rows": [
            {
                "completedAt": "2026-08-06",
                "archivedAt": "2026-08-06T18:20:00Z",
                "machineId": "C-01",
                "machineName": "CITIZEN 1",
                "workOrder": "320-1",
                "product": "R902740",
                "setupFamily": "piston",
                "process": "turning",
                "stage": "Delme bekliyor",
                "currentOperation": "Delme",
                "completedQuantity": 1920,
                "plannedStart": "2026-08-01",
                "plannedEnd": "2026-08-05",
                "deliveryDate": "",
            },
            {
                "completedAt": "2026-08-07",
                "archivedAt": "2026-08-07T11:00:00Z",
                "machineId": "C-02",
                "machineName": "CITIZEN 2",
                "workOrder": "321-1",
                "product": "R902741",
                "setupFamily": "center-pin",
                "process": "drilling",
                "stage": "GKM bekliyor",
                "currentOperation": "GKM",
                "completedQuantity": 960,
                "plannedStart": "2026-08-05",
                "plannedEnd": "2026-08-07",
                "deliveryDate": "",
            },
        ],
    }


def test_production_archive_workbook_contains_visible_rows_and_summary():
    workbook = load_workbook(BytesIO(build_production_archive_workbook(archive_payload())))
    sheet = workbook["WIP - Yarı Mamul"]
    assert sheet["A1"].value == "SELSA  ·  ÜRETİM ARŞİVİ  ·  YARI MAMULLER"
    assert sheet["A6"].value == 2
    assert sheet["C6"].value == 2880
    assert sheet["G6"].value == "Filtreli"
    assert sheet["A10"].value == "2026-08-06"
    assert sheet["E10"].value == "R902740"
    assert sheet["F10"].value == "Piston"
    assert sheet["G11"].value == "Delme"
    assert sheet["H10"].value == "Delme bekliyor"
    assert sheet["I10"].value == "Delme"
    assert sheet["K10"].value == 1920
    assert sheet["A9"].value == "Tamamlanma"
    assert sheet.auto_filter.ref == "A9:N11"
    assert sheet.freeze_panes == "A9"


def test_production_archive_workbook_separates_wip_delivery_and_scrap():
    base = archive_payload()
    wip_rows = [{**base["rows"][0], "availableQuantity": 1500, "nextOperation": "Çapak alma"}]
    delivered_rows = [{**base["rows"][1], "completedQuantity": 700, "deliveryDate": "2026-08-09"}]
    scrap_rows = [{**base["rows"][1], "completedQuantity": 260, "deliveryDate": ""}]
    payload = {
        "generatedAt": base["generatedAt"],
        "filtered": False,
        "sections": [
            {"status": "semi-finished", "eventDateLabel": "Tamamlanma", "totalAvailable": 1, "rows": wip_rows},
            {"status": "delivered", "eventDateLabel": "Teslim tarihi", "totalAvailable": 1, "rows": delivered_rows},
            {"status": "scrapped", "eventDateLabel": "Iskarta tarihi", "totalAvailable": 1, "rows": scrap_rows},
        ],
    }

    workbook = load_workbook(BytesIO(build_production_archive_workbook(payload)))

    assert workbook.sheetnames == ["WIP - Yarı Mamul", "Teslim Edilen", "Iskarta"]
    assert workbook["WIP - Yarı Mamul"]["K10"].value == 1500
    assert workbook["WIP - Yarı Mamul"]["J10"].value == "Çapak alma"
    assert workbook["Teslim Edilen"]["K10"].value == 700
    assert workbook["Iskarta"]["K10"].value == 260


def test_production_archive_endpoint_is_authenticated_and_returns_excel():
    payload = archive_payload()
    with TestClient(app) as client:
        assert client.post("/api/production-archive/export", json=payload).status_code == 401
        login = client.post("/api/auth/login", json={"password": "test-password"})
        headers = {"Authorization": f"Bearer {login.json()['token']}"}
        response = client.post("/api/production-archive/export", headers=headers, json=payload)
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        assert "Uretim_Arsivi_" in response.headers["content-disposition"]
        assert response.content.startswith(b"PK")


def test_mgmt_arch02_unknown_production_date_is_not_replaced_by_receipt_time():
    payload = archive_payload()
    row = payload["rows"][0]
    row.update(completedAt="Üretim tarihi bilinmiyor", archivedAt="2026-11-11T09:00:00Z", machineId="MANUEL", machineName="Manuel adet kaydı", workOrder="manual-observed-100", completedQuantity=100, availableQuantity=100, plannedStart="", plannedEnd="", process="drilling")
    payload["rows"] = [row]
    workbook = load_workbook(BytesIO(build_production_archive_workbook(payload)))
    sheet = workbook["WIP - Yarı Mamul"]
    assert sheet["A10"].value == "Üretim tarihi bilinmiyor"
    assert sheet["B10"].value == "MANUEL"
    assert sheet["G10"].value == "Delme"
    assert sheet["K10"].value == 100
    assert sheet["L10"].value is None and sheet["M10"].value is None
    assert "2026-11-11T09:00:00Z" not in [cell.value for cell in sheet[10]]


def test_journey_export_preserves_filtered_counts_dates_and_literals():
    rows = [dict(order="=1+2", product="P", quantity=q, status="Sevk edildi", date=day, difference=102)
            for day, q in [("2026-12-12", 1812), ("2026-12-14", 12)]]
    with TestClient(app) as client:
        url = "/api/charge-journey/export"
        assert client.post(url, json={"section": "Aktif", "rows": rows}).status_code == 401
        login = client.post("/api/auth/login", json={"password": "test-password"})
        headers = {"Authorization": f"Bearer {login.json()['token']}"}
        for section in ["Aktif", "Blokeli", "Arşiv", "145H"]:
            response = client.post(url, json={"section": section, "rows": rows}, headers=headers)
            assert response.status_code == 200
            sheet = load_workbook(BytesIO(response.content))[section]
            assert sheet.max_row == 3 and sheet["A2"].data_type == "s"
            assert sheet["A2"].value == "=1+2"
            assert sheet["C2"].value + sheet["C3"].value == 1824
            assert sheet["D2"].value.date().isoformat() == "2026-12-12"
            assert sheet.max_column == (6 if section == "145H" else 5)


def test_journey_mixed_package_keeps_full_receipt_and_other_share():
    from app.production_archive_export import build_journey_workbook

    rows = [dict(order="A", product="P", quantity=2513, otherQuantity=519, status="Sevk edildi")]
    for section in ("145H", "Arşiv"):
        sheet = load_workbook(BytesIO(build_journey_workbook(section, rows)))[section]
        assert sheet["C2"].value == 2513
        assert sheet.cell(1, sheet.max_column).value == "Diğer şarjlardan (adet)"
        assert sheet.cell(2, sheet.max_column).value == 519


def test_shipment_sheets_keep_the_last_transfer_separate_from_saved_delivery():
    from app.models import ProductionArchiveExportPayload
    row = dict(workOrder="320-TEST", product="R1", lastDate="2026-12-16", latest=200,
               total=700, open=1000, posted=0, excluded=700, reason="Kontrol", documents="=1+1")
    payload = ProductionArchiveExportPayload(**archive_payload(), shipmentSheets=[
        {"title": title, "rows": [row]} for title in ("Sevk edilenler", "Kontrol bekleyenler")])
    workbook = load_workbook(BytesIO(build_production_archive_workbook(payload.model_dump())))
    for sheet in ("Sevk edilenler", "Kontrol bekleyenler"):
        assert [cell.value for cell in workbook[sheet][2]][3:8] == [200, 700, 1000, 0, 700]
        assert workbook[sheet]["J2"].data_type == "s"
