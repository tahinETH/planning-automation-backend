from io import BytesIO

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app.auth import create_test_session
from app.main import app


def sample_day():
    first = dict(process="turning", machine="C-04", product="P1", workOrder="=1+1",
                 start="2026-12-17T23:00", end="2026-12-18T11:00", hourlyRate=22.25,
                 expected=267, good=250, scrap=6, variance=-17, note="")
    return dict(day="2026-12-18", start="2026-12-17T23:00", end="2026-12-18T23:00",
                capturedAt="2026-12-18T22:00", generatedAt="2026-12-19T08:00", shiftHours=8,
                rows=[first, dict(first, workOrder="W-2", start=first["end"], end="2026-12-18T19:00",
                                  product="P2", expected=178, good=185, scrap=None, variance=7),
                      dict(first, machine="B-01", process="deburring", product="P3", workOrder="W-3",
                           expected=258, hourlyRate=21.5, good=256, scrap=2, variance=-2),
                      dict(first, machine="D-01", process="drilling", product="P4", workOrder="W-4",
                           expected=240, hourlyRate=20, good=None, scrap=None, variance=None,
                           note="23.00 sınırında ara sayım yok.")],
                deliveries=[dict(product="P1", workOrder="W-1", quantity=20, at="2026-12-17T23:00", included=True),
                            dict(product="P1", workOrder="W-2", quantity=15, at="2026-12-18T21:00", included=True),
                            dict(product="P2", workOrder="W-5", quantity=60, at="2026-12-18", included=False)])


def test_main326_viewer_downloads_the_selected_period_as_literal_excel():
    url = "/api/daily-production/export"
    with TestClient(app) as client:
        assert client.post(url, json=sample_day()).status_code == 401
        headers = {"Authorization": "Bearer " + create_test_session("test-password", "viewer")}
        response = client.post(url, json=sample_day(), headers=headers)
        assert response.status_code == 200
        assert "Piston_Uretim_Teslimat_2026-12-18.xlsx" in response.headers["content-disposition"]
    book = load_workbook(BytesIO(response.content))
    assert book.sheetnames == ["Özet", "Üretim", "Teslimat"]
    summary, jobs, deliveries = book.worksheets
    assert "eksik olabilir" in summary["A3"].value
    assert [cell.value for cell in summary[6]] == ["Torna", 2, 445, 435, 6, -10, 0]
    assert [cell.value for cell in summary[7]] == ["Çapak alma", 1, 258, 256, 2, -2, 0]
    assert [cell.value for cell in summary[8]] == ["Delme", 1, None, None, None, None, 1]
    assert len(summary._charts) == 1
    assert jobs["C7"].data_type == "s" and jobs["C7"].value == "=1+1"
    assert [cell.value for cell in jobs[7][6:11]] == [22.25, 267, 250, 6, -17]
    assert jobs["K8"].value == 7 and jobs["K8"].number_format.startswith("+")
    assert jobs["I10"].value is None and jobs["K10"].value is None
    assert summary["C13"].value == deliveries["B6"].value == deliveries["B7"].value == 35
    assert summary["D13"].value == 1 and deliveries["E12"].value.endswith("toplam dışı")
    assert not any(c.data_type == "f" for sheet in book for row in sheet for c in row)


def test_main326_rejects_a_wrong_window_and_delivery_at_the_next_boundary():
    headers = {"Authorization": "Bearer " + create_test_session("test-password", "viewer")}
    with TestClient(app) as client:
        payload = sample_day()
        payload["start"] = "2026-12-18T00:00"
        assert client.post("/api/daily-production/export", json=payload, headers=headers).status_code == 422
        payload = sample_day()
        payload["deliveries"][0]["at"] = payload["end"]
        assert client.post("/api/daily-production/export", json=payload, headers=headers).status_code == 422


def test_main326_rejects_a_filter_request_for_the_piston_workbook():
    headers = {"Authorization": "Bearer " + create_test_session("test-password", "viewer"),
               "X-Production-Area": "cubuk-filtre"}
    with TestClient(app) as client:
        response = client.post("/api/daily-production/export", json=sample_day(), headers=headers)
    assert response.status_code == 422
