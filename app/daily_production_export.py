"""Render the read-only Piston production-day snapshot supplied by the report."""
from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timedelta
from io import BytesIO
from math import isclose
from typing import Literal

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .data_package import literal_text_cells


class _Row(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_max_length=256)
    product: str
    workOrder: str


class _Production(_Row):
    process: Literal["turning", "deburring", "drilling"]
    machine: str
    start: datetime | None
    end: datetime | None
    hourlyRate: float | None = Field(gt=0, le=1e9)
    expected: float | None = Field(ge=0, le=24e9)
    good: int | None = Field(ge=0, le=1e9)
    scrap: int | None = Field(ge=0, le=1e9)
    variance: float | None
    note: str

    @model_validator(mode="after")
    def check_variance(self):
        if self.good is None or self.expected is None:
            if self.variance is not None:
                raise ValueError("Fark için hedef ve sağlam adet gerekli.")
        elif self.variance is None or not isclose(self.variance, self.good - self.expected, abs_tol=1e-8):
            raise ValueError("Fark geçersiz.")
        return self


class _Delivery(_Row):
    at: datetime | date
    quantity: int = Field(gt=0, le=1e9)
    included: bool


class DailyProductionExportPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    day: date
    start: datetime
    end: datetime
    capturedAt: datetime | None
    generatedAt: datetime
    shiftHours: float = Field(gt=0, le=24)
    rows: list[_Production] = Field(max_length=10000)
    deliveries: list[_Delivery] = Field(max_length=10000)

    @model_validator(mode="after")
    def check_times(self):
        # Excel datetimes are local factory wall-clock values.
        end = datetime(self.day.year, self.day.month, self.day.day, 23)
        if self.day.year < 1901 or self.end != end or self.start != end - timedelta(days=1):
            raise ValueError("Üretim günü 23.00 sınırı geçersiz.")
        stamps = [self.capturedAt, self.generatedAt]
        for row in self.rows:
            stamps.extend([row.start, row.end])
        stamps.extend(d.at for d in self.deliveries if isinstance(d.at, datetime))
        if any(t and (t.tzinfo or t.year < 1900) for t in stamps):
            raise ValueError("Türkiye saati gerekli.")
        if any((row.expected is not None or row.good is not None or row.scrap is not None)
               and (not row.start or not row.end or not self.start <= row.start <= row.end <= end)
               for row in self.rows):
            raise ValueError("Üretim saati dönem dışında.")
        if any(d.included and (not isinstance(d.at, datetime) or not self.start <= d.at < end)
               for d in self.deliveries):
            raise ValueError("Teslimat üretim günü dışında.")
        return self


_NAVY, _BLUE, _GREEN = "16375B", "315C9B", "147355"
_INK, _WHITE, _SOFT, _AMBER = "19334D", "FFFFFF", "EFF5FB", "865513"
_QUANTITY, _SIGNED = "#,##0.00", "+#,##0.00;[Red]-#,##0.00;0.00"
_STAMP = "dd.mm.yyyy hh:mm"
_PROCESSES = {"turning": "Torna", "deburring": "Çapak alma", "drilling": "Delme"}


def _line(ws, index, values, *, background=None, text=_INK, bold=False, size=10, height=23):
    ws.row_dimensions[index].height = height
    for col, value in enumerate(values, 1):
        if isinstance(value, str):
            value = ILLEGAL_CHARACTERS_RE.sub("", value)
        cell = ws.cell(index, col, value)
        cell.font = Font(name="Aptos", size=size, color=text, bold=bold)
        cell.fill = PatternFill("solid", fgColor=background or (_SOFT if index % 2 else _WHITE))
        cell.alignment = Alignment(vertical="center", indent=1, wrap_text=isinstance(value, str))
        if isinstance(value, datetime):
            cell.number_format = _STAMP
        elif isinstance(value, (int, float)):
            cell.number_format = "#,##0"


def _band(ws, index, text, columns, *, title=False, warning=False):
    ws.merge_cells(start_row=index, end_row=index, start_column=1, end_column=columns)
    _line(ws, index, [text], background=_NAVY if title else "FFF2DB" if warning else _SOFT,
          text=_WHITE if title else _AMBER if warning else _INK, bold=title or warning,
          size=16 if title else 10, height=34 if title else 28)


def _page(ws, name, widths, data):
    ws.title = name
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    for i, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = width
    _band(ws, 1, f"Piston  ·  {name}  ·  {data.day:%d.%m.%Y}", len(widths), title=True)
    _band(ws, 2, f"{data.start:%d.%m.%Y %H:%M} – {data.end:%d.%m.%Y %H:%M}    |    Türkiye saati    |    Bitiş saati sonraki güne aittir.", len(widths))


def _header(ws, index, values):
    _line(ws, index, values, background=_BLUE, text=_WHITE, bold=True, height=29)


def _summary(ws, data):
    _page(ws, "Özet", [22, 18, 19, 19, 17, 20, 21], data)
    last = data.capturedAt.strftime("%d.%m.%Y %H:%M") if data.capturedAt else "bilinmiyor"
    missing = not data.capturedAt or data.capturedAt < data.end
    _band(ws, 3, f"Son CPM verisi {last}    |    Rapor {data.generatedAt:%d.%m.%Y %H:%M}"
          + ("    |    Dönem sonu verisi eksik olabilir." if missing else ""), 7, warning=missing)
    _header(ws, 5, ["Proses", "İş satırı", "Hedef", "Sağlam", "Iskarta", "Fark (+/−)", "Eksik satır"])
    for index, (key, label) in enumerate(_PROCESSES.items(), 6):
        jobs = [row for row in data.rows if row.process == key]
        comparable = [r for r in jobs if r.variance is not None]
        scraps = [r.scrap for r in jobs if r.scrap is not None]
        _line(ws, index, [label, len(jobs),
             sum(r.expected for r in comparable) if comparable else None,
             sum(r.good for r in comparable) if comparable else None,
             sum(scraps) if scraps else None,
             sum(r.variance for r in comparable) if comparable else None,
             len(jobs) - len(comparable)], bold=True)
        ws.cell(index, 3).number_format = _QUANTITY
        ws.cell(index, 6).number_format = _SIGNED
    _band(ws, 9, "Hedef, sağlam ve fark yalnız karşılaştırılabilen işlerin toplamıdır (adet). Prosesleri birbirine eklemeyin.", 7)
    _band(ws, 10, "Iskarta ayrı kaydedilen kayıpları gösterir. Boş hücre için yeterli veri yoktur.", 7)
    delivered = [r for r in data.deliveries if r.included]
    undated = len(data.deliveries) - len(delivered)
    _header(ws, 12, ["Teslimat", "Kayıt", "Adet", "Saat eksik", "Ürün sayısı", "", ""])
    _line(ws, 13, ["Kayıtlı teslim", len(delivered), sum(r.quantity for r in delivered) if delivered else None,
                   undated, len({r.product for r in delivered})], bold=True, text=_GREEN)
    if undated:
        _band(ws, 14, "Saati eksik kayıtlar iki üretim gününden birine ait olabilir. Bu kayıtlar toplam dışındadır.", 7, warning=True)
    if any(row.variance is not None for row in data.rows):
        chart = BarChart()
        chart.type = "col"
        chart.title = "Proses bazında hedef ve sağlam üretim"
        chart.y_axis.title = "Adet"
        chart.legend.position = "b"
        chart.width, chart.height = 21, 8
        chart.add_data(Reference(ws, min_col=3, max_col=4, min_row=5, max_row=8), titles_from_data=True)
        chart.set_categories(Reference(ws, min_col=1, min_row=6, max_row=8))
        for series, color in zip(chart.series, (_BLUE, _GREEN)):
            series.graphicalProperties.solidFill = color
        ws.add_chart(chart, "A16")
    else:
        _band(ws, 16, "Karşılaştırma için aynı işin hedefi ve sağlam üretimi gerekli.", 7, warning=True)


def build_daily_production_workbook(data: DailyProductionExportPayload) -> bytes:
    workbook = Workbook()
    _summary(workbook.active, data)
    jobs = workbook.create_sheet()
    _page(jobs, "Üretim", [18, 16, 22, 20, 23, 23, 16, 15, 14, 14, 16, 40], data)
    _band(jobs, 3, f"Güncel tezgah ve ürün hızı / {data.shiftHours:g} saat × dönem içindeki süre = hedef. Fark = sağlam − hedef. Tüm miktarlar adettir.", 12)
    _band(jobs, 4, "Kaynak uygulamadaki tamamlanmış prosesler ve açık işlerdir. Ara sayım yoksa dönem dışına taşan işlerin sağlam ve ıskarta adetleri boş kalır.", 12)
    _header(jobs, 6, ["Proses", "Tezgah", "İş emri", "Ürün", "Başlangıç", "Bitiş", "Adet / saat", "Hedef", "Sağlam", "Iskarta", "Fark (+/−)", "Açıklama"])
    for index, row in enumerate(data.rows, 7):
        _line(jobs, index, [_PROCESSES[row.process], row.machine, row.workOrder, row.product, row.start,
                           row.end, row.hourlyRate, row.expected, row.good, row.scrap, row.variance, row.note],
              height=37 if row.note else 24)
        for column in (7, 8, 11):
            jobs.cell(index, column).number_format = _SIGNED if column == 11 else _QUANTITY
    jobs.freeze_panes = "C7"
    jobs.auto_filter.ref = f"A6:L{jobs.max_row}"

    deliveries = workbook.create_sheet()
    _page(deliveries, "Teslimat", [24, 24, 24, 18, 39], data)
    _band(deliveries, 3, "Kayıtlı teslimatlar, kaydedilen şarj payına göre gösterilir. Aynı sevkiyatın CPM belgesi tekrar eklenmez.", 5)
    _header(deliveries, 5, ["Ürün", "Toplam adet"])
    totals = Counter()
    for row in data.deliveries:
        if row.included:
            totals[row.product] += row.quantity
    for index, item in enumerate(sorted(totals.items()), 6):
        _line(deliveries, index, item)
    _line(deliveries, 6 + len(totals), ["Toplam", sum(totals.values()) if totals else None], bold=True, text=_GREEN)
    header = 8 + len(totals)
    _header(deliveries, header, ["Teslim tarihi", "Ürün", "İş emri", "Adet", "Durum"])
    for index, row in enumerate(data.deliveries, header + 1):
        at = row.at if row.included else row.at.strftime("%d.%m.%Y")
        _line(deliveries, index, [at, row.product, row.workOrder, row.quantity,
              "Dahil" if row.included else "Saat eksik · toplam dışı"], text=_INK if row.included else _AMBER)
    deliveries.freeze_panes = "A4"
    deliveries.auto_filter.ref = f"A{header}:E{deliveries.max_row}"
    literal_text_cells(workbook)
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()
