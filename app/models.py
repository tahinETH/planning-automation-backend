from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from datetime import date


class FeedbackCreate(BaseModel):
    requestId: str | None = Field(default=None, min_length=1, max_length=128)
    body: str = Field(min_length=1, max_length=20_000)
    page_path: str = Field(default="", max_length=200)
    priority: Literal[1, 2, 3] = 2


class LoginRequest(BaseModel):
    password: str = Field(min_length=1, max_length=500)


class FeedbackUpdate(BaseModel):
    body: str | None = Field(default=None, min_length=1, max_length=20_000)
    status: Literal["active", "resolved", "canceled"] | None = None
    priority: Literal[1, 2, 3] | None = None


class CommentCreate(BaseModel):
    body: str = Field(min_length=1, max_length=10_000)


class CommentUpdate(BaseModel):
    body: str = Field(min_length=1, max_length=10_000)


class AppUpdateCreate(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    bullets: list[str] = Field(min_length=1, max_length=12)


class ScenarioPayload(BaseModel):
    worldRevision: str = ""
    revision: int | None = Field(default=None, ge=0)
    id: str = Field(min_length=1, max_length=128)
    name: str = Field(min_length=1, max_length=200)
    createdAt: str
    notes: str = ""
    seed: dict[str, Any]
    result: dict[str, Any]


    @field_validator("result")
    @classmethod
    def validate_result_summary(cls, value):
        if value.get("planRun") is not None and not isinstance(value["planRun"], dict):
            raise ValueError("Senaryo hesaplama kaydı geçersiz.")
        summary = value.get("summary")
        if summary is not None:
            if not isinstance(summary, dict):
                raise ValueError("Senaryo özeti geçersiz.")
            for field in ("plannedBatchCount", "unplannedBatchCount"):
                count = summary.get(field)
                if count is not None and (type(count) is not int or count < 0):
                    raise ValueError("Senaryo şarj sayısı negatif olmayan tam sayı olmalıdır.")
        return value


class DataPackagePayload(BaseModel):
    scope: Literal["parameters", "settings", "scenarios", "complete"]
    data: Any


class RevisionPayload(BaseModel):
    id: str
    orderId: str
    product: str
    status: str
    createdAt: str
    approvedAt: str
    original: dict[str, Any]
    requested: dict[str, Any]
    impact: dict[str, Any]
    seed: dict[str, Any]
    result: dict[str, Any]


class PlanningStatePayload(BaseModel):
    seed: dict[str, Any]
    flowSettingsVersion: int = 0
    routePlacementVersion: int = 0
    productionSplitVersion: int = 0
    processWaitSettingsVersion: int = 0
    stockPlanningVersion: int = 0
    monthlyPlanningVersion: int = 0
    expectedUpdatedAt: str | None = None
    force: bool = False
    mode: Literal["planning", "operational"] = "planning"


class TurningIdentityResolutionPayload(BaseModel):
    expectedUpdatedAt: str = Field(min_length=1)
    batchId: str = Field(min_length=1, max_length=200)
    action: Literal["work-order", "remove-duplicate"]
    workOrder: str = Field(default="", max_length=200)
    reason: str = Field(min_length=1, max_length=2000)
    confirmedDuplicate: bool = False


class PlanningDeltaPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: Literal[1]
    transactionId: str = Field(pattern=r"^[A-Za-z0-9_.:-]{1,128}$")
    expectedUpdatedAt: str = Field(max_length=100)
    baseHash: str = Field(pattern=r"^(?:[a-f0-9]{64})?$")
    delta: dict[str, Any]
    mode: Literal["planning", "operational"] = "planning"
    force: bool = False
    flowSettingsVersion: Literal[1] = 1
    routePlacementVersion: Literal[1] = 1
    productionSplitVersion: Literal[1] = 1
    processWaitSettingsVersion: Literal[1] = 1
    stockPlanningVersion: Literal[1] = 1
    monthlyPlanningVersion: Literal[1] = 1


class DemandImportHistoryPayload(BaseModel):
    id: str = Field(min_length=1, max_length=160)
    importedAt: str
    sourceFile: str = Field(min_length=1, max_length=255)
    snapshotDate: str
    dataset: dict[str, Any]
    summary: dict[str, Any]


class DeliveryPlanWeek(BaseModel):
    label: str = Field(min_length=1, max_length=80)
    kind: Literal["actual", "actual-before-order", "actual-after-order", "carryover", "plan"]


class DeliveryPlanRow(BaseModel):
    product: str = Field(min_length=1, max_length=100)
    family: str = Field(default="", max_length=100)
    orderQuantity: int = Field(ge=0)
    weeklyQuantities: list[int]


class DeliveryPlanPayload(BaseModel):
    startDate: str
    endDate: str
    category: str = Field(default="Üretim", min_length=1, max_length=100)
    orderDate: str = ""
    sourceFile: str = Field(default="", max_length=255)
    demandSource: Literal["customer-snapshot", "imported-orders", "manual-orders"] = "manual-orders"
    weeks: list[DeliveryPlanWeek]
    rows: list[DeliveryPlanRow]


class DeliveryDateInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1, max_length=512)
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")

    @field_validator("date")
    @classmethod
    def real_date(cls, value: str) -> str:
        date.fromisoformat(value)
        return value


class DeliveryReportRequest(BaseModel):
    excludeHeld: bool = Field(default=False, strict=True)
    manualDates: list[DeliveryDateInput] = Field(default_factory=list, max_length=20000)
    model_config = ConfigDict(extra="forbid")
    expectedRevision: str = Field(min_length=1, max_length=100)
    startDate: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    endDate: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    granularity: Literal["weekly", "daily"] | None = None
    scenarioId: str | None = Field(default=None, min_length=1, max_length=120)
    scenarioRevision: int | None = Field(default=None, ge=1)

    @field_validator("startDate", "endDate")
    @classmethod
    def real_date(cls, value: str) -> str:
        date.fromisoformat(value)
        return value

    @model_validator(mode="after")
    def validate_scenario_pair(self) -> "DeliveryReportRequest":
        if (self.scenarioId is None) != (self.scenarioRevision is None):
            raise ValueError("Kişisel taslak kimliği ve sürümü birlikte gönderilmelidir.")
        return self


class DeliveryReportExportRequest(DeliveryReportRequest):
    digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    calculationDate: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")


class OverviewSummary(BaseModel):
    demand: int = Field(ge=0)
    planned: int = Field(ge=0)
    plannedBatchCount: int = Field(ge=0)
    unplannedBatchCount: int = Field(ge=0)
    activeMachineCount: int = Field(ge=0)
    machineCount: int = Field(ge=0)
    machinesWithWorkCount: int = Field(ge=0)
    plannedMachineCount: int = Field(ge=0)


class OverviewQueueRow(BaseModel):
    kind: Literal["current", "planned"]
    position: int = Field(ge=0)
    product: str = Field(max_length=100)
    diameter: str = Field(default="", max_length=40)
    quantity: int = Field(ge=0)
    endDate: str = Field(default="", max_length=40)
    workOrder: str = Field(default="", max_length=120)


class OverviewMachine(BaseModel):
    id: str = Field(min_length=1, max_length=40)
    name: str = Field(default="", max_length=160)
    active: bool
    plannedCount: int = Field(ge=0)
    plannedQuantity: int = Field(ge=0)
    rows: list[OverviewQueueRow]


class OverviewFinding(BaseModel):
    severity: Literal["critical", "warning", "info"]
    title: str = Field(max_length=300)
    detail: str = Field(max_length=2_000)
    target: str = Field(default="", max_length=200)


class OverviewOperationRow(BaseModel):
    scrapPercent: float | None = Field(default=None, ge=0, le=100, allow_inf_nan=False)
    materialCode: str = Field(default="", max_length=160)
    unitWeightGrams: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    diameter: str = Field(default="", max_length=80)
    status: Literal["current", "planned"]
    position: int = Field(ge=0)
    product: str = Field(max_length=100)
    workOrder: str = Field(default="", max_length=120)
    quantity: int = Field(ge=0)
    setupKey: str = Field(default="", max_length=80)
    startDate: str = Field(default="", max_length=40)
    endDate: str = Field(default="", max_length=40)


class OverviewOperationResource(BaseModel):
    id: str = Field(min_length=1, max_length=40)
    name: str = Field(default="", max_length=160)
    rows: list[OverviewOperationRow]


class OverviewOperationPlan(BaseModel):
    scrapPercent: float = Field(default=2, ge=0, le=100, allow_inf_nan=False)
    process: Literal["turning", "drilling", "deburring", "gkm", "gtm", "diameter-grinding", "form-grinding", "measuring", "milling", "final-inspection", "filter-visual"]
    label: str = Field(max_length=60)
    totalQuantity: int = Field(ge=0)
    totalJobCount: int = Field(ge=0)
    omittedJobCount: int = Field(default=0, ge=0)
    resources: list[OverviewOperationResource]


class OverviewPrintRange(BaseModel):
    mode: Literal["date-range", "next-jobs"] = "date-range"
    startDate: str = Field(default="", max_length=40)
    endDate: str = Field(default="", max_length=40)
    dayCount: int = Field(default=0, ge=0, le=15)


class OverviewExportPayload(BaseModel):
    generatedAt: str
    createdAt: str = ""
    planState: Literal["planned", "empty"]
    dirty: bool
    selectedProcess: Literal["turning", "drilling", "deburring", "gkm", "gtm", "diameter-grinding", "form-grinding", "measuring", "milling", "final-inspection", "filter-visual"] | None = None
    printRange: OverviewPrintRange | None = None
    summary: OverviewSummary
    machines: list[OverviewMachine]
    operationPlans: list[OverviewOperationPlan] = Field(default_factory=list)
    findings: list[OverviewFinding] = []


class CalendarEventExportRow(BaseModel):
    eventType: Literal["maintenance", "overtime", "shift-change"]
    process: Literal["turning", "drilling", "deburring", "gkm", "gtm", "diameter-grinding", "form-grinding", "measuring", "milling", "final-inspection", "filter-visual", "filter-wait", "filter-quality", "filter-demand"]
    workCenterId: str = Field(min_length=1, max_length=40)
    workCenterName: str = Field(default="", max_length=160)
    name: str = Field(default="", max_length=300)
    startDate: str = Field(max_length=40)
    endDate: str = Field(max_length=40)
    shiftCount: int = Field(default=0, ge=0, le=3)
    status: Literal["active", "completed"]
    completedAt: str = Field(default="", max_length=80)


class CalendarEventExportPayload(BaseModel):
    generatedAt: str
    rows: list[CalendarEventExportRow]


class ProductionArchiveExportRow(BaseModel):
    completedAt: str = Field(max_length=40)
    archivedAt: str = Field(default="", max_length=80)
    machineId: str = Field(min_length=1, max_length=40)
    machineName: str = Field(default="", max_length=160)
    workOrder: str = Field(default="", max_length=120)
    product: str = Field(min_length=1, max_length=100)
    setupFamily: Literal["piston", "center-pin", "cubuk-filtre", ""] = ""
    process: Literal["turning", "drilling", "deburring", "washing", "gkm", "gtm", "diameter-grinding", "form-grinding", "measuring", "milling", "final-inspection", "filter-visual"]
    stage: str = Field(default="", max_length=160)
    currentOperation: str = Field(default="", max_length=80)
    nextOperation: str = Field(default="", max_length=80)
    completedQuantity: int = Field(ge=0)
    availableQuantity: int | None = Field(default=None, ge=0)
    plannedStart: str = Field(default="", max_length=40)
    plannedEnd: str = Field(default="", max_length=40)
    deliveryDate: str = Field(default="", max_length=40)


class ProductionArchiveExportSection(BaseModel):
    status: Literal["semi-finished", "delivered", "scrapped"]
    eventDateLabel: str = Field(default="Tamamlanma", min_length=1, max_length=60)
    totalAvailable: int = Field(ge=0)
    rows: list[ProductionArchiveExportRow]


class ShipmentExportRow(BaseModel):
    workOrder: str = Field(max_length=120)
    product: str = Field(max_length=100)
    lastDate: str | None = Field(default=None, max_length=50)
    latest: int | None = Field(default=None, ge=0)
    total: int = Field(ge=0)
    open: int = Field(ge=0)
    posted: int = Field(ge=0)
    excluded: int = Field(ge=0)
    reason: str = Field(max_length=240)
    documents: str = Field(max_length=32767)


class ShipmentExportSheet(BaseModel):
    title: Literal["Sevk edilenler", "Kontrol bekleyenler"]
    rows: list[ShipmentExportRow]


class ProductionArchiveExportPayload(BaseModel):
    shipmentSheets: list[ShipmentExportSheet] = Field(default_factory=list, max_length=2)
    generatedAt: str
    filtered: bool = False
    sections: list[ProductionArchiveExportSection] = Field(default_factory=list)
    # Legacy single-sheet payload remains accepted for older deployed frontends.
    status: Literal["semi-finished", "delivered", "scrapped"] = "semi-finished"
    eventDateLabel: str = Field(default="Tamamlanma", min_length=1, max_length=60)
    totalAvailable: int = Field(default=0, ge=0)
    rows: list[ProductionArchiveExportRow] = Field(default_factory=list)


class JourneyExportRow(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order: str = Field(max_length=200)
    product: str = Field(max_length=200)
    quantity: int = Field(ge=0, le=1_000_000_000)
    status: str = Field(max_length=250)
    date: str | None = Field(default=None, max_length=10)
    difference: int | None = None
    otherQuantity: int | None = Field(default=None, gt=0)

    @field_validator("date")
    @classmethod
    def _calendar_day(cls, value: str | None) -> str | None:
        if value is not None and date.fromisoformat(value).isoformat() != value:
            raise ValueError("Tarih geçersiz.")
        return value


class JourneyExportPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    section: Literal["Aktif", "Blokeli", "Arşiv", "145H"]
    rows: list[JourneyExportRow] = Field(min_length=1, max_length=50000)
