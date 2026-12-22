"""Strict, bounded payload schemas for Piston CPM snapshots and collector protocol."""
from __future__ import annotations

from datetime import datetime
import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


EXCLUDED_SCRAP_DEPOTS = frozenset({"ISK", "149"})


def _check_finite(value: float, allow_negative: bool = False) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
        raise ValueError("Sayısal değer geçersiz.")
    if not allow_negative and value < 0:
        raise ValueError("Negatif değer kabul edilmez.")
    return float(value)


def _check_iso_timestamp(value: str) -> str:
    text = value.strip()
    if not text:
        raise ValueError("Zaman damgası boş olamaz.")
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("Zaman damgası ISO-8601 formatında olmalıdır.") from exc
    if parsed.tzinfo is None:
        raise ValueError("Zaman damgası saat dilimi içermelidir.")
    return text


def _clean_code(value: str, max_len: int = 40, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        raise ValueError("Kod alanı metin olmalıdır.")
    text = value.strip()
    if not allow_empty and not text:
        raise ValueError("Kod alanı boş olamaz.")
    if len(text) > max_len or any(ord(ch) < 32 for ch in text):
        raise ValueError("Kod alanı geçersiz karakter veya uzunluk içeriyor.")
    return text


class CpmOtherDepotQty(BaseModel):
    model_config = ConfigDict(extra="forbid")

    depotCode: str = Field(..., max_length=24)
    depotName: str = Field("", max_length=120)
    kg: float = Field(...)

    @field_validator("depotCode")
    @classmethod
    def _val_code(cls, v: str) -> str:
        return _clean_code(v, 24)

    @field_validator("kg")
    @classmethod
    def _val_kg(cls, v: float) -> float:
        return _check_finite(v, allow_negative=True)


class CpmWarehouseStock(BaseModel):
    """Physical balances per item in its own unit. Never a planning input."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    materialCode: str = Field(max_length=40)
    materialName: str = Field(max_length=200)
    unit: str = Field(max_length=16)
    depot141: float = Field(allow_inf_nan=False, strict=True)
    depot320: float = Field(allow_inf_nan=False, strict=True)

    @field_validator("materialCode")
    @classmethod
    def _code(cls, value: str) -> str:
        return _clean_code(value)


class CpmRawMaterialRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    materialCode: str = Field(..., max_length=40)
    materialName: str = Field("", max_length=200)
    unit: str = Field("KG", max_length=16)
    depot141Kg: float = Field(0.0)
    depot320Kg: float = Field(0.0)
    depot230Kg: float = Field(0.0)
    totalAvailableKg: float = Field(0.0)
    depot250Kg: float = Field(0.0)
    depot960Kg: float = Field(0.0)
    otherDepots: list[CpmOtherDepotQty] = Field(default_factory=list, max_length=32)

    @field_validator("materialCode")
    @classmethod
    def _val_code(cls, v: str) -> str:
        return _clean_code(v, 40)

    @field_validator("depot141Kg", "depot320Kg", "depot230Kg", "totalAvailableKg", "depot250Kg", "depot960Kg")
    @classmethod
    def _val_num(cls, v: float) -> float:
        return _check_finite(v, allow_negative=True)


class CpmProductDepotStock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    depotCode: str = Field(..., max_length=24)
    depotName: str = Field("", max_length=120)
    version: str = Field("", max_length=32)
    qty: float = Field(...)

    @field_validator("depotCode")
    @classmethod
    def _val_depot(cls, v: str) -> str:
        return _clean_code(v, 24)

    @field_validator("version")
    @classmethod
    def _val_version(cls, v: str) -> str:
        # Preserve leading zeros and empty string exactly.
        return _clean_code(v, 32, allow_empty=True)

    @field_validator("qty")
    @classmethod
    def _val_qty(cls, v: float) -> float:
        return _check_finite(v, allow_negative=True)


class CpmProductStockRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product: str = Field(..., max_length=40)
    drillingQueueQty: float = Field(0.0)
    deburringQueueQty: float = Field(0.0)
    gkmQueueQty: float = Field(0.0)
    gkmCompletedQty: float = Field(0.0)
    formFrontQueueQty: float = Field(0.0)
    millFrontQueueQty: float = Field(0.0)
    filterVisualFrontQty: float = Field(0.0)
    fasonHeatTreatmentQty: float = Field(0.0)
    filterCompletedQty: float = Field(0.0)
    finishedWarehouseQty: float = Field(0.0)
    consignmentQty: float = Field(0.0)
    scrapExcludedQty: float = Field(0.0)
    depots: list[CpmProductDepotStock] = Field(default_factory=list, max_length=64)

    @field_validator("product")
    @classmethod
    def _val_product(cls, v: str) -> str:
        return _clean_code(v, 40)

    @field_validator(
        "drillingQueueQty",
        "deburringQueueQty",
        "gkmQueueQty",
        "gkmCompletedQty",
        "formFrontQueueQty",
        "millFrontQueueQty",
        "filterVisualFrontQty",
        "fasonHeatTreatmentQty",
        "filterCompletedQty",
        "finishedWarehouseQty",
        "consignmentQty",
        "scrapExcludedQty",
    )
    @classmethod
    def _val_qty(cls, v: float) -> float:
        return _check_finite(v, allow_negative=False)


class CpmWorkOrderMachineOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    machineCode: str = Field(..., max_length=32)
    machineName: str = Field("", max_length=120)
    erpCode: str = Field("", max_length=40)
    producedQty: float = Field(0.0)
    totalProducedQty: float | None = Field(default=None)
    goodQty: float | None = Field(default=None)
    scrapQty: float = Field(0.0)
    runCount: int = Field(0, ge=0)
    lastRunAt: str | None = Field(default=None, max_length=64)

    @field_validator("machineCode")
    @classmethod
    def _val_machine(cls, v: str) -> str:
        return _clean_code(v, 32)

    @field_validator("producedQty", "scrapQty")
    @classmethod
    def _val_qty(cls, v: float) -> float:
        return _check_finite(v, allow_negative=False)

    @field_validator("totalProducedQty", "goodQty")
    @classmethod
    def _val_opt_qty(cls, v: float | None) -> float | None:
        return None if v is None else _check_finite(v, allow_negative=False)


class CpmRunEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    rowId: str = Field(max_length=64)
    machineCode: str = Field(max_length=40)
    quantity: float | None
    scrapQty: float | None
    day: str | None = Field(default=None, max_length=10)


class CpmStockMovement(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lineId: str = Field(min_length=1, max_length=160)
    trace: str = Field(min_length=1, max_length=40)
    product: str = Field(min_length=1, max_length=40)
    source: str = Field(max_length=40)
    destination: str = Field(max_length=40)
    documentAt: str = Field(min_length=10, max_length=10)
    quantity: int = Field(strict=True, ge=-1_000_000_000, le=1_000_000_000)
    cancellationCode: str | None = Field(default=None, max_length=40)

    @field_validator("documentAt")
    @classmethod
    def _date(cls, value: str) -> str:
        if datetime.strptime(value, "%Y-%m-%d").date().isoformat() != value:
            raise ValueError("Evrak tarihi geçersiz.")
        return value

    @field_validator("lineId")
    @classmethod
    def _identity(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Evrak satırı eksik.")
        return value.strip()


class CpmWarehouseDocument(CpmStockMovement):
    packageNumber: str | None = Field(default=None, pattern=r"^RZ[0-9]{1,30}$", exclude_if=lambda v: v is None)
    ownQuantity: int | None = Field(default=None, strict=True, gt=0, exclude_if=lambda v: v is None)
    packageReview: bool = Field(default=False, strict=True, exclude_if=lambda v: not v)
    destination: Literal["145H"]

    @model_validator(mode="after")
    def _line(self):
        if ((self.packageNumber is None) != (self.ownQuantity is None)
                or self.ownQuantity is not None and (self.ownQuantity > self.quantity or self.packageReview)):
            raise ValueError("Paketleme kaynağı veya şarj miktarı geçersiz.")
        if not self.source.strip() or self.source.strip().upper() == "145H" or not self.quantity:
            raise ValueError("145H evrak satırı veya miktarı geçersiz.")
        return self


class CpmWorkOrderStage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    operationNo: str | None = Field(default=None, max_length=40, exclude_if=lambda value: value is None)
    operationTotalQty: float | None = Field(default=None, allow_inf_nan=False, exclude_if=lambda value: value is None)
    operationScrapQty: float | None = Field(default=None, allow_inf_nan=False, exclude_if=lambda value: value is None)
    detailScrapQty: float | None = Field(default=None, allow_inf_nan=False, exclude_if=lambda value: value is None)
    operationRuns: list[CpmRunEvidence] | None = Field(default=None, max_length=128, exclude_if=lambda value: value is None)
    scrapEntries: list[CpmRunEvidence] | None = Field(default=None, max_length=128, exclude_if=lambda value: value is None)
    isemriNo: str = Field(..., max_length=40)
    version: str = Field("", max_length=32)
    workCenterCode: str = Field(..., max_length=24)
    workCenterName: str = Field("", max_length=120)
    targetQty: float = Field(0.0)
    producedQty: float = Field(0.0)
    totalProducedQty: float | None = Field(default=None)
    goodQty: float | None = Field(default=None)
    scrapQty: float = Field(0.0)
    opStatus: int = Field(0)
    lastMachineCode: str | None = Field(default=None, max_length=32)
    lastMachineName: str | None = Field(default=None, max_length=120)
    lastErpCode: str | None = Field(default=None, max_length=40)
    lastRunAt: str | None = Field(default=None, max_length=64)
    lastShift: str | None = Field(default=None, max_length=32)
    machineOutputs: list[CpmWorkOrderMachineOutput] = Field(default_factory=list, max_length=16)

    @field_validator("isemriNo", "workCenterCode")
    @classmethod
    def _val_codes(cls, v: str) -> str:
        return _clean_code(v, 40)

    @field_validator("version")
    @classmethod
    def _val_version(cls, v: str) -> str:
        return _clean_code(v, 32, allow_empty=True)

    @field_validator("targetQty", "producedQty", "scrapQty")
    @classmethod
    def _val_qty(cls, v: float) -> float:
        return _check_finite(v, allow_negative=False)

    @field_validator("totalProducedQty", "goodQty")
    @classmethod
    def _val_opt_qty(cls, v: float | None) -> float | None:
        return None if v is None else _check_finite(v, allow_negative=False)


class CpmWorkOrderRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    uretimNo: str = Field(..., max_length=40)
    product: str = Field(..., max_length=40)
    targetQty: float = Field(0.0)
    orderDate: str = Field("", max_length=32)
    orderStatus: int = Field(0)
    currentStage: Literal[
        "not-started",
        "turning-in-progress",
        "drilling-queue",
        "drilling-in-progress",
        "deburring-queue",
        "deburring-in-progress",
        "washing-queue",
        "washing-in-progress",
        "gkm-queue",
        "gkm-in-progress",
        "gkm-completed",
        "gtm-queue",
        "gtm-in-progress",
        "diameter-grinding-queue",
        "diameter-grinding-in-progress",
        "form-grinding-queue",
        "form-grinding-in-progress",
        "measuring-queue",
        "measuring-in-progress",
        "milling-queue",
        "milling-in-progress",
        "fason-heat-treatment",
        "fason-phosphate",
        "final-inspection-queue",
        "final-inspection-in-progress",
        "filter-visual-queue",
        "filter-visual-in-progress",
        "filter-completed",
    ]
    turningMachineCode: str | None = Field(default=None, max_length=32)
    turningMachineName: str | None = Field(default=None, max_length=120)
    turningErpCode: str | None = Field(default=None, max_length=40)
    turningProducedQty: float = Field(0.0)
    turningTotalProducedQty: float | None = Field(default=None)
    turningGoodQty: float | None = Field(default=None)
    turningScrapQty: float | None = Field(default=None)
    turningLastRunAt: str | None = Field(default=None, max_length=64)
    fasonDispatchedQty: float = Field(0.0)
    fasonReturnedQty: float = Field(0.0)
    warehouse145hStatus: Literal["unavailable", "schema-mismatch", "review", "read"] | None = Field(default=None, exclude_if=lambda value: value is None)
    warehouse145hDocuments: list[CpmWarehouseDocument] | None = Field(default=None, max_length=64, exclude_if=lambda value: value is None)
    otherStockMovements: list[CpmStockMovement] | None = Field(default=None, max_length=128, exclude_if=lambda value: value is None)
    warehouseTransferredQty: float = Field(0.0)
    warehouseLastTransferAt: str | None = Field(default=None, max_length=64)
    turningMachineOutputs: list[CpmWorkOrderMachineOutput] = Field(default_factory=list, max_length=16)
    stages: list[CpmWorkOrderStage] = Field(default_factory=list, max_length=24)

    @field_validator("uretimNo", "product")
    @classmethod
    def _val_id(cls, v: str) -> str:
        return _clean_code(v, 40)

    @field_validator(
        "targetQty",
        "turningProducedQty",
        "fasonDispatchedQty",
        "fasonReturnedQty",
        "warehouseTransferredQty",
    )
    @classmethod
    def _val_qty(cls, v: float) -> float:
        return _check_finite(v, allow_negative=False)

    @field_validator("turningTotalProducedQty", "turningGoodQty", "turningScrapQty")
    @classmethod
    def _val_opt_qty(cls, v: float | None) -> float | None:
        return None if v is None else _check_finite(v, allow_negative=False)


class CpmBomWeightRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product: str = Field(..., max_length=40)
    materialCode: str = Field(..., max_length=40)
    materialName: str = Field("", max_length=200)
    grams: float = Field(...)
    unit: str = Field("GRAM", max_length=16)

    @field_validator("product", "materialCode")
    @classmethod
    def _val_code(cls, v: str) -> str:
        return _clean_code(v, 40)

    @field_validator("grams")
    @classmethod
    def _val_grams(cls, v: float) -> float:
        return _check_finite(v, allow_negative=False)


class CpmCycleTimeRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product: str = Field(..., max_length=40)
    version: str = Field("", max_length=32)
    workCenterCode: str = Field(..., max_length=24)
    resourceCode: str = Field(..., max_length=32)
    resourceName: str = Field("", max_length=120)
    erpWorkCenterCode: str = Field("", max_length=40)
    cycleSeconds: float = Field(...)

    @field_validator("product", "workCenterCode", "resourceCode")
    @classmethod
    def _val_codes(cls, v: str) -> str:
        return _clean_code(v, 40)

    @field_validator("version", "erpWorkCenterCode")
    @classmethod
    def _val_opt(cls, v: str) -> str:
        return _clean_code(v, 40, allow_empty=True)

    @field_validator("cycleSeconds")
    @classmethod
    def _val_sec(cls, v: float) -> float:
        return _check_finite(v, allow_negative=False)


class CpmResourceRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resourceCode: str = Field(..., max_length=32)
    resourceName: str = Field("", max_length=120)
    erpWorkCenterCode: str = Field("", max_length=40)
    active: bool = True

    @field_validator("resourceCode")
    @classmethod
    def _val_code(cls, v: str) -> str:
        return _clean_code(v, 32)

    @field_validator("erpWorkCenterCode")
    @classmethod
    def _val_erp(cls, v: str) -> str:
        return _clean_code(v, 40, allow_empty=True)


class CpmRouteStepRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product: str = Field(..., max_length=40)
    version: str = Field("", max_length=32)
    opNo: int = Field(10, ge=0, le=9999)
    workCenterCode: str = Field(..., max_length=24)
    workCenterName: str = Field("", max_length=120)
    active: bool = True

    @field_validator("product", "workCenterCode")
    @classmethod
    def _val_codes(cls, v: str) -> str:
        return _clean_code(v, 40)

    @field_validator("version")
    @classmethod
    def _val_ver(cls, v: str) -> str:
        return _clean_code(v, 32, allow_empty=True)


class CpmMachineStoppageRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., max_length=80)
    machineCode: str = Field(..., max_length=32)
    machineName: str = Field("", max_length=120)
    erpWorkCenterCode: str = Field("", max_length=40)
    reasonCode: str = Field("", max_length=32)
    reasonName: str = Field("", max_length=160)
    startedAt: str = Field(..., max_length=64)
    endedAt: str | None = Field(default=None, max_length=64)
    durationMinutes: float = Field(0.0)
    shift: str | None = Field(default=None, max_length=40)
    uretimNo: str | None = Field(default=None, max_length=40)

    @field_validator("id", "machineCode")
    @classmethod
    def _val_req_code(cls, v: str) -> str:
        return _clean_code(v, 80)

    @field_validator("erpWorkCenterCode", "reasonCode")
    @classmethod
    def _val_opt_code(cls, v: str) -> str:
        return _clean_code(v, 40, allow_empty=True)

    @field_validator("startedAt")
    @classmethod
    def _val_started(cls, v: str) -> str:
        return _check_iso_timestamp(v)

    @field_validator("endedAt")
    @classmethod
    def _val_ended(cls, v: str | None) -> str | None:
        return _check_iso_timestamp(v) if v else None

    @field_validator("durationMinutes")
    @classmethod
    def _val_dur(cls, v: float) -> float:
        return _check_finite(v, allow_negative=False)


class CpmShiftRosterRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    machineCode: str = Field(..., max_length=32)
    machineName: str = Field("", max_length=120)
    weekStart: str = Field(..., max_length=16)
    shiftCount: int = Field(3, ge=0, le=3)
    note: str = Field("", max_length=200)

    @field_validator("machineCode", "weekStart")
    @classmethod
    def _val_code(cls, v: str) -> str:
        return _clean_code(v, 32)


class CpmCallOffReleaseRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    documentNo: str = Field(..., max_length=64)
    product: str = Field(..., max_length=40)
    customerName: str = Field("", max_length=160)
    dueDate: str = Field(..., max_length=16)
    quantity: float = Field(...)
    status: str = Field("released", max_length=32)

    @field_validator("documentNo", "product", "dueDate")
    @classmethod
    def _val_req(cls, v: str) -> str:
        return _clean_code(v, 64)

    @field_validator("quantity")
    @classmethod
    def _val_qty(cls, v: float) -> float:
        return _check_finite(v, allow_negative=False)


class CpmNonPistonMachineActivity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    machineCode: str = Field(..., max_length=32)
    machineName: str = Field("", max_length=120)
    uretimNo: str = Field(..., max_length=40)
    product: str = Field("", max_length=40)
    lastRunAt: str | None = Field(default=None, max_length=64)

    @field_validator("machineCode")
    @classmethod
    def _val_machine(cls, v: str) -> str:
        return _clean_code(v, 32)

    @field_validator("uretimNo")
    @classmethod
    def _val_wo(cls, v: str) -> str:
        return _clean_code(v, 40)

    @field_validator("product")
    @classmethod
    def _val_product(cls, v: str) -> str:
        return _clean_code(v, 40, allow_empty=True)


class CpmParametersSection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    bomWeights: list[CpmBomWeightRow] = Field(default_factory=list, max_length=500)
    cycleTimes: list[CpmCycleTimeRow] = Field(default_factory=list, max_length=4000)
    resources: list[CpmResourceRow] = Field(default_factory=list, max_length=200)
    routeSteps: list[CpmRouteStepRow] = Field(default_factory=list, max_length=4000)


class CpmPistonSnapshotPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schemaVersion: Literal[1] = 1
    area: Literal["torna", "cubuk-filtre"] = "torna"
    company: Literal["17"] = "17"
    collectorId: str = Field(..., min_length=1, max_length=80)
    triggerKind: Literal["scheduled-15m", "on-demand", "manual"] = "manual"
    requestId: str | None = Field(default=None, max_length=64)
    startedAt: str = Field(..., max_length=64)
    capturedAt: str = Field(..., max_length=64)
    rawMaterialScope: str = Field("141+320", max_length=40)
    warehouseStocks: list[CpmWarehouseStock] | None = Field(
        default=None, max_length=5000, exclude_if=lambda value: value is None
    )
    rawMaterials: list[CpmRawMaterialRow] = Field(default_factory=list, max_length=200)
    productStocks: list[CpmProductStockRow] = Field(default_factory=list, max_length=500)
    workOrders: list[CpmWorkOrderRow] = Field(default_factory=list, max_length=2000)
    parameters: CpmParametersSection = Field(default_factory=CpmParametersSection)
    machineStoppages: list[CpmMachineStoppageRow] = Field(default_factory=list, max_length=500)
    shiftRoster: list[CpmShiftRosterRow] = Field(default_factory=list, max_length=500)
    callOffReleases: list[CpmCallOffReleaseRow] = Field(default_factory=list, max_length=1000)
    nonPistonMachineActivities: list[CpmNonPistonMachineActivity] = Field(default_factory=list, max_length=200)

    @field_validator("startedAt", "capturedAt")
    @classmethod
    def _val_ts(cls, v: str) -> str:
        return _check_iso_timestamp(v)

    @field_validator("collectorId")
    @classmethod
    def _val_collector(cls, v: str) -> str:
        return _clean_code(v, 80)

    @model_validator(mode="after")
    def _check_uniqueness(self) -> "CpmPistonSnapshotPayload":
        if self.area == "cubuk-filtre" and self.rawMaterials:
            if self.rawMaterialScope != "141+230" or any(row.unit.strip().upper() != "KG" for row in self.rawMaterials):
                raise ValueError("Çubuk Filtre hammadde stokları 141 ve 230 ambarlarından kg olarak gelmelidir.")
        if self.warehouseStocks is not None:
            if self.area != "torna" or self.rawMaterialScope != "141+320":
                raise ValueError("Ambar listesi yalnız Piston 141 ve 320 kapsamına aittir.")
            codes = {r.materialCode.upper() for r in self.warehouseStocks}
            if len(codes) != len(self.warehouseStocks):
                raise ValueError("Ambar stok kodları tekrarlanamaz.")
            if any(r.unit.strip().upper() != "KG" for r in self.rawMaterials):
                raise ValueError("Piston tüketim tablosu yalnız kg kabul eder.")
        rm_codes = [row.materialCode for row in self.rawMaterials]
        if len(rm_codes) != len(set(rm_codes)):
            raise ValueError("Hammadde kodları tekrarlanamaz.")
        for row in self.rawMaterials:
            if self.area == "cubuk-filtre":
                expected = round(row.depot141Kg + row.depot230Kg, 4)
                if abs(row.totalAvailableKg - expected) > 0.01:
                    raise ValueError("totalAvailableKg alanı depot141Kg + depot230Kg toplamına eşit olmalıdır.")
            else:
                expected = round(row.depot141Kg + row.depot320Kg, 4)
                if abs(row.totalAvailableKg - expected) > 0.01:
                    raise ValueError("totalAvailableKg alanı depot141Kg + depot320Kg toplamına eşit olmalıdır.")
        prod_codes = [row.product for row in self.productStocks]
        if len(prod_codes) != len(set(prod_codes)):
            raise ValueError("Ürün stok kodları tekrarlanamaz.")
        seen_lines: set[str] = set()
        for order in self.workOrders:
            if (order.warehouse145hStatus == "read") != (order.warehouse145hDocuments is not None):
                raise ValueError("145H okuma durumu ile satır listesi uyuşmuyor.")
            if order.warehouse145hStatus is not None:
                if self.area == "cubuk-filtre" and not order.uretimNo.startswith("230-"):
                    raise ValueError("Çubuk Filtre sevkinde 230 iş emri gerekir.")
                if order.warehouseTransferredQty or order.warehouseLastTransferAt:
                    raise ValueError("145H inceleme verisi otomatik teslimat özeti ile birleştirilemez.")
            for line in (order.warehouse145hDocuments or []) + (order.otherStockMovements or []):
                if ((self.area != "torna" and order.otherStockMovements) or line.trace != order.uretimNo or
                        line.product.upper() != order.product.upper() or line.lineId in seen_lines):
                    raise ValueError("Stok hareketi iş emri veya ürünle eşleşmiyor ya da tekrarlanmış.")
                seen_lines.add(line.lineId)
        wo_codes = [row.uretimNo for row in self.workOrders]
        if len(wo_codes) != len(set(wo_codes)):
            raise ValueError("Üretim emri numaraları (URETIMNO) tekrarlanamaz.")
        return self


CpmAreaSnapshotPayload = CpmPistonSnapshotPayload


class CpmCollectorHeartbeatPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    collectorId: str = Field(..., min_length=1, max_length=80)
    area: Literal["torna", "cubuk-filtre"] = "torna"
    vpnConnected: bool = False
    intervalSeconds: int = Field(900, ge=60, le=86400)
    nextScheduledAt: str | None = Field(default=None, max_length=64)
    lastError: str | None = Field(default=None, max_length=400)

    @field_validator("collectorId")
    @classmethod
    def _val_collector(cls, v: str) -> str:
        return _clean_code(v, 80)

    @field_validator("nextScheduledAt")
    @classmethod
    def _val_next(cls, v: str | None) -> str | None:
        return _check_iso_timestamp(v) if v else None


class CpmCollectorFailurePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    collectorId: str = Field(..., min_length=1, max_length=80)
    area: Literal["torna", "cubuk-filtre"] = "torna"
    triggerKind: Literal["scheduled-15m", "on-demand", "manual"] = "manual"
    requestId: str | None = Field(default=None, max_length=64)
    errorCode: str = Field(..., min_length=1, max_length=64)
    errorMessage: str = Field(..., min_length=1, max_length=500)

    @field_validator("collectorId", "errorCode")
    @classmethod
    def _val_code(cls, v: str) -> str:
        return _clean_code(v, 80)
