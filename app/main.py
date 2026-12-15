from __future__ import annotations
from typing import Literal

import json
import mimetypes
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import Body, Depends, FastAPI, File, Header, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, StreamingResponse, Response

from .production_area import ProductionAreaMiddleware, production_area, area_available
from .auth import CurrentUser, create_test_session, current_user, require_admin, require_area_writer, effective_area_roles, resolve_role
from .config import settings
from .database import PlanningStateConflict, ProtectedSettingsChange, all_app_updates, all_feedback, app_update_record, connection, demand_import_history, feedback_record, init_database, list_app_user_area_roles, now_iso, order_details, planning_state, planning_state_history, production_archive_history, revisions, save_demand_import_history, save_planning_state, set_app_user_area_role
from .database import planning_history_summaries, planning_history_detail, revision_summaries, revision_detail
from .data_package import DataPackageError, MAX_DATA_PACKAGE_BYTES, SCOPE_LABELS, build_data_package, parse_data_package
from .delivery_plan import DeliveryPlanError, build_delivery_plan
from .delivery_reports import DeliveryReportError, report_snapshot
from .models import DeliveryReportRequest, DeliveryReportExportRequest, TurningIdentityResolutionPayload
from .models import JourneyExportPayload, AppUpdateCreate, CalendarEventExportPayload, CommentCreate, CommentUpdate, DataPackagePayload, DemandImportHistoryPayload, FeedbackCreate, FeedbackUpdate, LoginRequest, OverviewExportPayload, PlanningStatePayload, ProductionArchiveExportPayload, RevisionPayload, ScenarioPayload
from .models import PlanningDeltaPayload
from .database import merge_filter_platform_records, migrate_saved_direct_gkm_route, planning_transaction_status, sync_shipped_app_updates
from .calendar_export import build_calendar_event_workbook
from .overview_export import build_overview_workbook
from .order_import import MAX_XLSX_BYTES, OrderImportError, parse_order_xlsx
from .production_archive_export import build_journey_workbook, build_production_archive_workbook
from .production_sync import production_snapshot, production_sync_status_payload, pull_production_state
from .ravi.routes import router as ravi_router
from .type_requests import router as type_requests_router
from .parameter_sheet import router as parameter_sheet_router
from .cpm.config import validate_cpm_pilot_command
from .cpm.routes import router as cpm_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_database()
    migrate_saved_direct_gkm_route()
    if area_available("cubuk-filtre"):
        token = production_area.set("cubuk-filtre")
        try:
            init_database()
        finally:
            production_area.reset(token)
        merge_filter_platform_records()
    seed_path = getattr(settings, "shipped_app_updates_path", None)
    if seed_path is not None and getattr(settings, "app_env", "").lower() != "test":
        sync_shipped_app_updates(seed_path)
    yield


app = FastAPI(title="Selsa Planlama API", version="1.0.0", lifespan=lifespan)
app.include_router(ravi_router)
app.include_router(type_requests_router)
app.include_router(parameter_sheet_router)
app.include_router(cpm_router)
app.add_middleware(GZipMiddleware, minimum_size=1024, compresslevel=3)
app.add_middleware(ProductionAreaMiddleware)
app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins), allow_credentials=True, allow_methods=["*"], allow_headers=["*"], expose_headers=["X-Production-Area", "X-Planning-Generation"])


def require_feedback(db, feedback_id: str) -> dict[str, Any]:
    record = feedback_record(db, feedback_id)
    if record is None or record.get("production_area") != production_area.get():
        raise HTTPException(status_code=404, detail="Geri bildirim bulunamadı")
    return record


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


if settings.app_env == "test" and settings.auth_test_mode:
    @app.post("/api/auth/login")
    def login(payload: LoginRequest):
        return {"token": create_test_session(payload.password), "name": "Test Yöneticisi"}


@app.get("/api/me")
def me(user: CurrentUser = Depends(current_user)):
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "readOnly": user.read_only,
        "areaRoles": user.area_roles,
        "readOnlyAreas": sorted(area for area, role in user.area_roles.items() if role == "viewer"),
        "productionDateCorrectionVersion": 1,
        "availableAreas": [area for area in ("torna", "cubuk-filtre") if area_available(area)],
    }


def area_role_items():
    items = list_app_user_area_roles()
    for item in items:
        base = resolve_role("", None, item.pop("baseRole"))
        item["roles"] = effective_area_roles(base, item["roles"])
    return items


@app.get("/api/admin/area-roles")
def get_admin_area_roles(_: CurrentUser = Depends(require_admin)):
    return {"items": area_role_items()}


@app.put("/api/admin/area-roles")
def put_admin_area_role(payload: dict[str, Any] = Body(...), user: CurrentUser = Depends(require_admin)):
    email = str(payload.get("email") or "").strip().lower()
    if email == user.email.lower():
        raise HTTPException(422, "Yönetici her iki alanda da tam yetkilidir.")
    if set(payload) != {"email", "assignment"}:
        raise HTTPException(422, "Tek bir planlama yetkisi seçin.")
    try:
        set_app_user_area_role(email, payload["assignment"])
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return {"items": area_role_items()}


@app.get("/api/app-updates")
def get_app_updates(_: CurrentUser = Depends(current_user)):
    return all_app_updates()


@app.post("/api/app-updates", status_code=201)
def create_app_update(payload: AppUpdateCreate, _: CurrentUser = Depends(require_admin)):
    title = payload.title.strip()
    bullets = [bullet.strip() for bullet in payload.bullets if bullet.strip()]
    if not title or not bullets:
        raise HTTPException(status_code=422, detail="Başlık ve en az bir değişiklik maddesi gerekli")
    if any(len(bullet) > 500 for bullet in bullets):
        raise HTTPException(status_code=422, detail="Değişiklik maddeleri 500 karakteri geçemez")
    update_id, timestamp = str(uuid.uuid4()), now_iso()
    with connection(shared=True) as db:
        db.execute(
            "INSERT INTO app_updates(id,title,bullets_json,created_at,seen_at) VALUES(?,?,?,?,NULL)",
            (update_id, title, json.dumps(bullets, ensure_ascii=False), timestamp),
        )
        return app_update_record(db, update_id)


@app.post("/api/app-updates/{update_id}/seen")
def mark_app_update_seen(update_id: str, _: CurrentUser = Depends(require_area_writer)):
    with connection(shared=True) as db:
        record = app_update_record(db, update_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Güncelleme bulunamadı")
        if record["seen_at"] is None:
            db.execute("UPDATE app_updates SET seen_at=? WHERE id=?", (now_iso(), update_id))
        return app_update_record(db, update_id)


@app.patch("/api/app-updates/{update_id}")
def edit_app_update(update_id: str, payload: AppUpdateCreate, _: CurrentUser = Depends(require_admin)):
    title = payload.title.strip()
    bullets = [bullet.strip() for bullet in payload.bullets if bullet.strip()]
    if not title or not bullets:
        raise HTTPException(status_code=422, detail="Başlık ve en az bir değişiklik maddesi gerekli")
    if any(len(bullet) > 500 for bullet in bullets):
        raise HTTPException(status_code=422, detail="Değişiklik maddeleri 500 karakteri geçemez")
    with connection(shared=True) as db:
        if app_update_record(db, update_id) is None:
            raise HTTPException(status_code=404, detail="Güncelleme bulunamadı")
        db.execute("UPDATE app_updates SET title=?,bullets_json=? WHERE id=?",
                   (title, json.dumps(bullets, ensure_ascii=False), update_id))
        return app_update_record(db, update_id)


@app.delete("/api/app-updates/{update_id}")
def delete_app_update(update_id: str, _: CurrentUser = Depends(require_admin)):
    with connection(shared=True) as db:
        deleted = db.execute("DELETE FROM app_updates WHERE id=?", (update_id,))
        if deleted.rowcount == 0:
            raise HTTPException(status_code=404, detail="Güncelleme bulunamadı")
    return {"ok": True}


@app.get("/api/orders")
def get_orders(_: CurrentUser = Depends(current_user)):
    return order_details()


@app.put("/api/orders")
def put_orders(payload: list[dict[str, Any]], _: CurrentUser = Depends(require_area_writer)):
    raise HTTPException(409, "Sipariş değişikliğini sürüm kontrolüyle ortak girdilerden kaydedin.")


@app.post("/api/order-imports/preview")
async def preview_order_import(file: UploadFile = File(...), monthly: bool = False, daily: bool = False, _: CurrentUser = Depends(current_user)):
    if not file.filename or not file.filename.lower().endswith((".xlsx", ".xlsm") if production_area.get() == "cubuk-filtre" else (".xlsx",)):
        raise HTTPException(status_code=422, detail="Bu üretim alanı için geçerli Excel dosyası seçin.")
    content = await file.read(MAX_XLSX_BYTES + 1)
    try:
        if (monthly or daily) and production_area.get() != "cubuk-filtre":
            raise OrderImportError("Çubuk Filtre dosyası yalnız kendi alanına uygulanabilir.")
        if monthly and daily:
            raise OrderImportError("Aylık sipariş veya günlük sevkiyat dosyası seçin.")
        preview = parse_order_xlsx(content, allow_filter_daily=production_area.get() == "cubuk-filtre", allow_filter_monthly=monthly)
        if daily and preview.get("format") != "filter-daily":
            raise OrderImportError("Excel dosyasında Sevkiyat Planı sayfası bulunamadı.")
    except OrderImportError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return {"fileName": Path(file.filename).name, **preview}


@app.get("/api/order-imports/monthly-template")
def get_filter_monthly_template(
    year: int = Query(...),
    reference_date: str | None = Query(None),
    _: CurrentUser = Depends(current_user),
):
    from datetime import date as date_cls
    from .filter_monthly_import import build_filter_monthly_template
    if production_area.get() != "cubuk-filtre":
        raise HTTPException(status_code=422, detail="Aylık şablon yalnız Çubuk Filtre alanındadır.")
    ref_date = None
    if reference_date is not None:
        try:
            ref_date = date_cls.fromisoformat(reference_date)
        except ValueError:
            raise HTTPException(status_code=422, detail="Referans tarihi geçersiz.") from None
    try:
        content = build_filter_monthly_template(year, reference_date=ref_date)
    except OrderImportError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return Response(content, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": 'attachment; filename="hazir-uretim-sablonu.xlsx"'})


@app.get("/api/order-imports/history")
def get_order_import_history(_: CurrentUser = Depends(current_user)):
    return demand_import_history()


@app.post("/api/order-imports/history", status_code=201)
def post_order_import_history(payload: DemandImportHistoryPayload, user: CurrentUser = Depends(require_area_writer)):
    return save_demand_import_history(payload.model_dump())


def _delivery_scope(payload: DeliveryReportRequest, basis: str | None = None) -> dict:
    scope = {"startDate": payload.startDate, "endDate": payload.endDate}
    if basis is not None:
        scope["basis"] = basis
    if payload.granularity is not None:
        scope["granularity"] = payload.granularity
    return scope


@app.post("/api/delivery-plan/preview")
def preview_delivery_plan(payload: DeliveryReportRequest, user: CurrentUser = Depends(current_user)):
    try:
        return report_snapshot(
            payload.expectedRevision,
            _delivery_scope(payload),
            scenario_id=payload.scenarioId,
            scenario_revision=payload.scenarioRevision,
            user=user,
        )
    except DeliveryReportError as error:
        raise HTTPException(status_code=error.status, detail=str(error)) from error


@app.post("/api/delivery-plan/export")
def export_delivery_plan(payload: DeliveryReportExportRequest, user: CurrentUser = Depends(current_user)):
    template_path = Path(__file__).resolve().parents[1] / "teslimat_plani.xlsx"
    try:
        snapshot = report_snapshot(
            payload.expectedRevision,
            _delivery_scope(payload),
            payload.calculationDate,
            scenario_id=payload.scenarioId,
            scenario_revision=payload.scenarioRevision,
            user=user,
        )
        if snapshot["digest"] != payload.digest:
            raise DeliveryReportError("Teslimat önizlemesi değişti. Yeniden inceleyin.", 409)
        if not snapshot["report"]["complete"]:
            raise DeliveryReportError("Teslim tarihi belirlenemeyen işler var. Tam teslimat planı indirilemez.")
        verification = {key: snapshot[key] for key in ["revision", "engineVersion", "calculationDate", "calculatedAt", "digest"]}
        basis_parts: list[str] = []
        if snapshot.get("scenarioId"):
            basis_parts.append(f"Kişisel taslak: {snapshot.get('scenarioName') or snapshot['scenarioId']} (sürüm {snapshot['scenarioRevision']})")
        if payload.granularity == "daily":
            basis_parts.append("Günlük görünüm")
        elif payload.granularity == "weekly":
            basis_parts.append("Haftalık görünüm")
        if basis_parts:
            verification["basis"] = " · ".join(basis_parts)
        content = build_delivery_plan(template_path, {**snapshot["report"]["payload"], "verification": verification})
        # A file is certified against this accepted revision, never claimed live forever.
        current = planning_state()
        if not current or current["updatedAt"] != payload.expectedRevision:
            raise DeliveryReportError("Dosya hazırlanırken plan değişti. Önizlemeyi yenileyin.", 409)
        if payload.scenarioId is not None:
            from .collaboration import get_scenario
            latest_scenario = get_scenario(payload.scenarioId, user)
            if latest_scenario.get("revision") != payload.scenarioRevision:
                raise DeliveryReportError("Dosya hazırlanırken kişisel taslak değişti. Önizlemeyi yenileyin.", 409)
    except DeliveryReportError as error:
        raise HTTPException(status_code=error.status, detail=str(error)) from error
    except DeliveryPlanError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    prefix = "Teslimat_Plani_Taslak_" if payload.scenarioId else "Teslimat_Plani_"
    granularity_part = "Gunluk_" if payload.granularity == "daily" else ""
    filename = f"{prefix}{granularity_part}{payload.startDate}_{payload.endDate}.xlsx"
    return StreamingResponse(
        iter([content]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/delivery-plan/cnc-plus-three/preview")
def preview_cnc_delivery_plan(payload: DeliveryReportRequest, user: CurrentUser = Depends(current_user)):
    if production_area.get() != "torna":
        raise HTTPException(status_code=422, detail="CNC + 3 gün raporu yalnız Piston üretim alanında kullanılabilir.")
    try:
        return report_snapshot(
            payload.expectedRevision,
            _delivery_scope(payload, "cnc-plus-three"),
            scenario_id=payload.scenarioId,
            scenario_revision=payload.scenarioRevision,
            user=user,
        )
    except DeliveryReportError as error:
        raise HTTPException(status_code=error.status, detail=str(error)) from error


@app.post("/api/delivery-plan/cnc-plus-three/export")
def export_cnc_delivery_plan(payload: DeliveryReportExportRequest, user: CurrentUser = Depends(current_user)):
    if production_area.get() != "torna":
        raise HTTPException(status_code=422, detail="CNC + 3 gün raporu yalnız Piston üretim alanında kullanılabilir.")
    template_path = Path(__file__).resolve().parents[1] / "teslimat_plani.xlsx"
    try:
        snapshot = report_snapshot(
            payload.expectedRevision,
            _delivery_scope(payload, "cnc-plus-three"),
            payload.calculationDate,
            scenario_id=payload.scenarioId,
            scenario_revision=payload.scenarioRevision,
            user=user,
        )
        if snapshot["digest"] != payload.digest:
            raise DeliveryReportError("Teslimat önizlemesi değişti. Yeniden inceleyin.", 409)
        if not snapshot["report"]["complete"]:
            raise DeliveryReportError("Teslim tarihi belirlenemeyen işler var. Tam teslimat planı indirilemez.")
        basis_parts = []
        if snapshot.get("scenarioId"):
            basis_parts.append(f"Kişisel taslak ({snapshot.get('scenarioName') or snapshot['scenarioId']} · sürüm {snapshot['scenarioRevision']})")
        basis_parts.append("Geçici tahmin: Torna CNC bitişi + 3 takvim günü")
        if payload.granularity == "daily":
            basis_parts.append("Günlük görünüm")
        elif payload.granularity == "weekly":
            basis_parts.append("Haftalık görünüm")
        basis_label = " · ".join(basis_parts)
        content = build_delivery_plan(template_path, {**snapshot["report"]["payload"], "verification": {**{key: snapshot[key] for key in ["revision", "engineVersion", "calculationDate", "calculatedAt", "digest"]}, "basis": basis_label}})
        # A file is certified against this accepted revision, never claimed live forever.
        current = planning_state()
        if not current or current["updatedAt"] != payload.expectedRevision:
            raise DeliveryReportError("Dosya hazırlanırken plan değişti. Önizlemeyi yenileyin.", 409)
        if payload.scenarioId is not None:
            from .collaboration import get_scenario
            latest_scenario = get_scenario(payload.scenarioId, user)
            if latest_scenario.get("revision") != payload.scenarioRevision:
                raise DeliveryReportError("Dosya hazırlanırken kişisel taslak değişti. Önizlemeyi yenileyin.", 409)
    except DeliveryReportError as error:
        raise HTTPException(status_code=error.status, detail=str(error)) from error
    except DeliveryPlanError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    prefix = "Teslimat_Plani_Taslak_CNC_3_Gun_" if payload.scenarioId else "Teslimat_Plani_CNC_3_Gun_"
    granularity_part = "Gunluk_" if payload.granularity == "daily" else ""
    filename = f"{prefix}{granularity_part}{payload.startDate}_{payload.endDate}.xlsx"
    return StreamingResponse(
        iter([content]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/general-overview/export")
def export_general_overview(payload: OverviewExportPayload, _: CurrentUser = Depends(current_user)):
    content = build_overview_workbook(payload.model_dump())
    process_name = {"turning": "Torna", "drilling": "Delme", "deburring": "Capak_Alma", "gkm": "GKM", "gtm": "GTM", "diameter-grinding": "Cap_Taslama", "form-grinding": "Form_Taslama", "measuring": "Olcme", "milling": "Freze", "final-inspection": "Final_Kontrol", "filter-visual": "Goz_Kontrol"}.get(payload.selectedProcess or "")
    if process_name and payload.printRange:
        filename = f"{process_name}_Saha_Plani_Siradaki_10_Is.xlsx" if payload.printRange.mode == "next-jobs" else f"{process_name}_Saha_Plani_{payload.printRange.startDate}_{payload.printRange.endDate}.xlsx"
    else:
        filename = f"{process_name}_Genel_Plani_{datetime.now().date().isoformat()}.xlsx" if process_name else f"Genel_Plan_Operasyonlar_{datetime.now().date().isoformat()}.xlsx"
    return StreamingResponse(
        iter([content]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/calendar-events/export")
def export_calendar_events(payload: CalendarEventExportPayload, _: CurrentUser = Depends(current_user)):
    content = build_calendar_event_workbook(payload.model_dump())
    filename = f"Bakim_Mesai_Vardiya_Detayi_{datetime.now().date().isoformat()}.xlsx"
    return StreamingResponse(
        iter([content]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/charge-journey/export")
def export_charge_journey(payload: JourneyExportPayload, _: CurrentUser = Depends(current_user)):
    content = build_journey_workbook(payload.section, [row.model_dump() for row in payload.rows])
    return StreamingResponse(
        iter([content]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="Sarj_Yolculugu.xlsx"'},
    )


@app.post("/api/production-archive/export")
def export_production_archive(payload: ProductionArchiveExportPayload, _: CurrentUser = Depends(current_user)):
    content = build_production_archive_workbook(payload.model_dump())
    filename = f"Uretim_Arsivi_{datetime.now().date().isoformat()}.xlsx"
    return StreamingResponse(
        iter([content]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/data-packages/export")
def export_data_package(payload: DataPackagePayload, user: CurrentUser = Depends(current_user)):
    if payload.scope in ("settings", "complete") and not user.is_admin:
        raise HTTPException(status_code=403, detail="Ayarlar paketlerine yalnızca yöneticiler erişebilir")
    plans = None
    if payload.scope == "scenarios":
        requested = payload.data if isinstance(payload.data, list) else payload.data.get("scenarios", [])
        records = {item["id"]: collaboration.get_scenario(item["id"], user) for item in requested}
        from .scenario_plans import scenario_plans
        plans = scenario_plans(requested, records.get)
    content = build_data_package(payload.scope, payload.data, plans=plans)
    filename = f"Selsa_{SCOPE_LABELS[payload.scope]}_{datetime.now().date().isoformat()}.xlsx"
    return StreamingResponse(
        iter([content]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/data-packages/{scope}/import")
async def import_data_package(scope: str, file: UploadFile = File(...), user: CurrentUser = Depends(require_area_writer)):
    if scope not in SCOPE_LABELS:
        raise HTTPException(status_code=404, detail="Veri paketi kapsamı bulunamadı.")
    if scope in ("settings", "complete") and not user.is_admin:
        raise HTTPException(status_code=403, detail="Ayarlar paketlerini yalnızca yöneticiler içe aktarabilir")
    if not file.filename or not file.filename.lower().endswith((".xlsx", ".xlsm") if production_area.get() == "cubuk-filtre" else (".xlsx",)):
        raise HTTPException(status_code=422, detail="Bu üretim alanı için geçerli Excel dosyası seçin.")
    content = await file.read(MAX_DATA_PACKAGE_BYTES + 1)
    try:
        data = parse_data_package(content, scope)
    except DataPackageError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return {"fileName": Path(file.filename).name, "scope": scope, "data": data}


@app.get("/api/planning-state")
def get_planning_state(_: CurrentUser = Depends(current_user)):
    return planning_state()


@app.get("/api/planning-state/transactions/{transaction_id}")
def get_planning_transaction_status(transaction_id: str, user: CurrentUser = Depends(current_user)):
    try:
        return planning_transaction_status(user.id, transaction_id)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.get("/api/planning-state/history")
def get_planning_state_history(summary: bool = False, _: CurrentUser = Depends(current_user)):
    return planning_history_summaries() if summary else planning_state_history()


@app.get("/api/planning-state/history/{record_id}")
def get_planning_history_detail(record_id: str, _: CurrentUser = Depends(current_user)):
    record = planning_history_detail(record_id)
    if record is None:
        raise HTTPException(404, "Versiyon kaydı bulunamadı.")
    return record


@app.get("/api/production-archive/history")
def get_production_archive_history(_: CurrentUser = Depends(current_user)):
    return production_archive_history()


@app.get("/api/production-snapshot")
def get_production_snapshot(
    staging_pull_token: str | None = Header(default=None, alias="X-Staging-Pull-Token"),
):
    return production_snapshot(staging_pull_token)


@app.get("/api/production-sync/status")
def get_production_sync_status(_: CurrentUser = Depends(current_user)):
    return production_sync_status_payload()


@app.post("/api/production-sync/pull")
def post_production_sync(payload: dict[str, Any] | None = Body(default=None), _: CurrentUser = Depends(require_admin)):
    body = payload or {}
    if body.get("action") == "apply":
        expected = body.get("expected")
        fields = {"sourceDigest", "localDigest", "localUpdatedAt", "baselineDigest"}
        if (not isinstance(expected, dict) or not fields.issubset(expected)
                or not isinstance(expected.get("sourceDigest"), str)
                or not isinstance(expected.get("localUpdatedAt"), str)
                or any(expected.get(key) is not None and not isinstance(expected.get(key), str) for key in ("localDigest", "baselineDigest"))):
            raise HTTPException(status_code=422, detail="Önizleme bilgisi eksik veya geçersiz.")
    choices = body.get("choices")
    if choices is not None and (not isinstance(choices, dict) or any(
            key not in {"physical", "orders", "annotations"} or not isinstance(value, str)
            or value not in ({"keep-local", "use-source", "combine"} if key == "annotations" else {"keep-local", "use-source"})
            for key, value in choices.items())):
        raise HTTPException(status_code=422, detail="Yenileme seçimleri geçersiz.")
    return pull_production_state(body.get("action"), body.get("expected"), body.get("choices"))


@app.patch("/api/planning-state")
def patch_planning_state(payload: PlanningDeltaPayload, user: CurrentUser = Depends(require_area_writer),
                         x_planning_session_id: str | None = Header(default=None)):
    try:
        saved = save_planning_state({}, payload.expectedUpdatedAt, payload.force, payload.mode,
            actor_id=user.id, actor_name=user.name, can_manage_settings=user.is_admin, shared_inputs_only=True,
            request_id=payload.transactionId, session_id=x_planning_session_id or "",
            delta=payload.delta, base_hash=payload.baseHash, transaction_id=payload.transactionId,
            flow_settings_version=payload.flowSettingsVersion, route_placement_version=payload.routePlacementVersion,
            production_split_version=payload.productionSplitVersion, process_wait_settings_version=payload.processWaitSettingsVersion,
            stock_planning_version=payload.stockPlanningVersion, monthly_planning_version=payload.monthlyPlanningVersion)
        if saved["replayed"]:
            return saved
        # The browser already holds the submitted state. Return only the commit
        # receipt and server validation corrections on the normal write path.
        return {key: value for key, value in saved.items() if key not in {"seed", "historyEntry", "archiveSnapshot"}} | {
            "historyEntry": {key: value for key, value in saved["historyEntry"].items() if key != "seed"}}
    except PlanningStateConflict as error:
        raise HTTPException(status_code=409, detail={"message": "Ortak kayıt değişti. Yerel kopyayı koruyarak güncel sürümü inceleyin.", "current": error.current}) from error
    except ProtectedSettingsChange as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.put("/api/planning-state")
def put_planning_state(payload: PlanningStatePayload, user: CurrentUser = Depends(require_area_writer),
                       x_planning_request_id: str | None = Header(default=None),
                       x_planning_session_id: str | None = Header(default=None)):
    try:
        return save_planning_state(
            payload.seed,
            payload.expectedUpdatedAt,
            payload.force,
            payload.mode,
            actor_id=user.id,
            actor_name=user.name,
            request_id=x_planning_request_id or "",
            session_id=x_planning_session_id or "",
            can_manage_settings=user.is_admin, shared_inputs_only=True,
            flow_settings_version=payload.flowSettingsVersion,
            route_placement_version=payload.routePlacementVersion,
            production_split_version=payload.productionSplitVersion,
            process_wait_settings_version=payload.processWaitSettingsVersion,
            stock_planning_version=payload.stockPlanningVersion,
            monthly_planning_version=payload.monthlyPlanningVersion,
        )
    except PlanningStateConflict as error:
        raise HTTPException(status_code=409, detail={"message": "Planlama verisi başka bir oturumda güncellendi.", "current": error.current}) from error
    except ProtectedSettingsChange as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.post("/api/planning-state/identity-resolution")
def resolve_turning_identity(payload: TurningIdentityResolutionPayload, user: CurrentUser = Depends(require_area_writer),
                             x_planning_request_id: str | None = Header(default=None),
                             x_planning_session_id: str | None = Header(default=None)):
    try:
        return save_planning_state({}, payload.expectedUpdatedAt, mode="operational",
            actor_id=user.id, actor_name=user.name, can_manage_settings=user.is_admin,
            request_id=x_planning_request_id or "", session_id=x_planning_session_id or "",
            route_placement_version=1, production_split_version=1, process_wait_settings_version=1, flow_settings_version=1, stock_planning_version=1, monthly_planning_version=1, identity_resolution=payload.model_dump(exclude={"expectedUpdatedAt"}))
    except PlanningStateConflict as error:
        raise HTTPException(status_code=409, detail={"message": "Ortak kayıt değişti. Güncel kayıtları yükleyip incelemeyi tekrarlayın.", "current": error.current}) from error
    except (ValueError, ProtectedSettingsChange) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


from . import collaboration

@app.get("/api/scenarios")
def get_scenarios(user: CurrentUser = Depends(current_user)):
    return collaboration.list_scenarios(user)

@app.get("/api/scenarios/list")
def get_scenario_summaries(limit: int = Query(default=20, ge=1, le=100), offset: int = Query(default=0, ge=0), ownership: Literal["all", "mine", "shared"] = "all", user: CurrentUser = Depends(current_user)):
    return collaboration.list_scenarios(user, limit, offset, ownership)

@app.get("/api/scenarios/{scenario_id}")
def get_scenario(scenario_id: str, user: CurrentUser = Depends(current_user)):
    return collaboration.get_scenario(scenario_id, user)

@app.post("/api/scenarios", status_code=201)
def post_scenario(payload: ScenarioPayload, user: CurrentUser = Depends(require_area_writer)):
    return collaboration.save_scenario(payload.model_dump(), user, imported=True)

@app.delete("/api/scenarios/{scenario_id}")
def remove_scenario(scenario_id: str, revision: int = Query(ge=0), user: CurrentUser = Depends(require_area_writer)):
    return collaboration.delete_scenario(scenario_id, revision, user)

@app.post("/api/scenarios/{scenario_id}/fork", status_code=201)
def fork_scenario(scenario_id: str, requestId: str | None = Query(default=None, min_length=1, max_length=128), user: CurrentUser = Depends(require_area_writer)):
    return collaboration.fork_scenario(scenario_id, user, requestId)

@app.post("/api/scenarios/{scenario_id}/share")
def share_scenario(scenario_id: str, revision: int, shared: bool, user: CurrentUser = Depends(require_area_writer)):
    return collaboration.share_scenario(scenario_id, revision, shared, user)


from pydantic import BaseModel, Field, ConfigDict, field_validator

class ScenarioDeltaRequest(BaseModel):
    responseMode: Literal["compact-v1"] | None = None
    resetAction: Literal["history-restore"] | None = None
    worldRevision: str
    requestId: str = Field(min_length=1, max_length=128)
    revision: int = Field(ge=1)
    delta: dict

class ProductionCommandRequest(BaseModel):
    responseMode: Literal["compact-v1"] | None = None
    model_config = ConfigDict(extra="forbid")
    requestId: str = Field(min_length=1, max_length=128)
    expectedBasis: str = Field(min_length=64, max_length=64)
    command: dict

    @field_validator("command")
    @classmethod
    def bounded_command(cls, value):
        if set(value) != {"kind", "args"} or not isinstance(value.get("kind"), str) or not isinstance(value.get("args"), list) or len(value["args"]) > 8:
            raise ValueError("Üretim komutu geçersiz.")
        if len(json.dumps(value, allow_nan=False).encode()) > 1024 * 1024:
            raise ValueError("Üretim komutu boyutu sınırı aşıldı.")
        return value

class PublishPlanRequest(BaseModel):
    responseMode: Literal["compact-v1"] | None = None
    previewId: str | None = None
    revision: int = Field(ge=0)
    worldRevision: str
    previousId: str | None = None

class ScenarioFromWorldRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1, max_length=128)
    name: str = Field(min_length=1, max_length=200)
    requestId: str = Field(min_length=1, max_length=128)
    worldRevision: str
    delta: dict

@app.post("/api/scenarios/from-world", status_code=201)
def create_scenario_from_world(payload: ScenarioFromWorldRequest, user: CurrentUser = Depends(require_area_writer)):
    return collaboration.create_scenario_from_world(payload.model_dump(), user)

@app.patch("/api/scenarios/{scenario_id}")
def patch_scenario(scenario_id: str, payload: ScenarioDeltaRequest, user: CurrentUser = Depends(require_area_writer)):
    return collaboration.patch_scenario(scenario_id, payload.model_dump(), user)

@app.post("/api/scenarios/{scenario_id}/publication-preview")
def publication_preview(scenario_id: str, payload: PublishPlanRequest, user: CurrentUser = Depends(require_area_writer)):
    return collaboration.publication_preview(scenario_id, payload.model_dump(), user)

@app.post("/api/scenarios/{scenario_id}/publish")
def publish_scenario(scenario_id: str, payload: PublishPlanRequest, user: CurrentUser = Depends(require_area_writer)):
    return collaboration.publish_scenario(scenario_id, payload.model_dump(), user)

@app.post("/api/production/commands")
def production_command(payload: ProductionCommandRequest, user: CurrentUser = Depends(require_area_writer)):
    try:
        validate_cpm_pilot_command(production_area.get(), payload.command)
        return collaboration.production_command(payload.model_dump(), user)
    except ProtectedSettingsChange as error:
        raise HTTPException(403, str(error)) from error
    except ValueError as error:
        raise HTTPException(422, str(error)) from error

@app.get("/api/collaboration/requests/{request_id}")
def collaboration_request_status(request_id: str, kind: str, user: CurrentUser = Depends(current_user)):
    return collaboration.request_status(request_id, kind, user)

@app.get("/api/collaboration/status")
def collaboration_status(baseWorldRevision: str | None = None, _: CurrentUser = Depends(current_user)):
    return collaboration.collaboration_status(baseWorldRevision)

@app.get("/api/revisions")
def get_revisions(summary: bool = False, _: CurrentUser = Depends(current_user)):
    return revision_summaries() if summary else revisions()


@app.get("/api/revisions/{record_id}")
def get_revision_detail(record_id: str, _: CurrentUser = Depends(current_user)):
    record = revision_detail(record_id)
    if record is None:
        raise HTTPException(404, "Sipariş revizyonu bulunamadı.")
    return record


@app.post("/api/revisions", status_code=201)
def post_revision(payload: RevisionPayload, _: CurrentUser = Depends(require_area_writer)):
    raise HTTPException(409, "Resmi sipariş revizyonu için üretim komutunu kullanın. Kişisel öneriyi taslakta kaydedin.")


@app.get("/api/feedbacks")
def get_feedbacks(_: CurrentUser = Depends(current_user)):
    return all_feedback()


@app.post("/api/feedbacks", status_code=201)
def create_feedback(payload: FeedbackCreate, user: CurrentUser = Depends(require_area_writer)):
    from . import request_receipts
    area = production_area.get()
    feedback_id, timestamp = str(uuid.uuid4()), now_iso()
    identity = {**payload.model_dump(exclude={"requestId"}), "production_area": area}
    with connection(shared=True) as db:
        db.execute("BEGIN IMMEDIATE")
        receipt = request_receipts.replay(db, user.id, "feedback", payload.requestId, identity)
        if receipt:
            return require_feedback(db, receipt["id"])
        db.execute(
            "INSERT INTO feedbacks(id,author_id,author_name,page_path,body,status,priority,production_area,created_at,updated_at) VALUES(?,?,?,?,?,'active',?,?,?,?)",
            (feedback_id, user.id, user.name, payload.page_path, payload.body.strip(), payload.priority, area, timestamp, timestamp),
        )
        request_receipts.record(db, user.id, "feedback", payload.requestId, identity, {"id": feedback_id})
        return feedback_record(db, feedback_id)


@app.patch("/api/feedbacks/{feedback_id}")
def update_feedback(feedback_id: str, payload: FeedbackUpdate, _: CurrentUser = Depends(require_area_writer)):
    with connection(shared=True) as db:
        db.execute("BEGIN IMMEDIATE")
        current = require_feedback(db, feedback_id)
        body = payload.body.strip() if payload.body is not None else current["body"]
        status = payload.status or current["status"]
        priority = payload.priority if payload.priority is not None else current["priority"]
        timestamp = now_iso()
        resolved_at = (current.get("resolved_at") or timestamp) if status == "resolved" else None
        canceled_at = (current.get("canceled_at") or timestamp) if status == "canceled" else None
        db.execute("UPDATE feedbacks SET body=?,status=?,priority=?,updated_at=?,resolved_at=?,canceled_at=? WHERE id=?", (body, status, priority, timestamp, resolved_at, canceled_at, feedback_id))
        return feedback_record(db, feedback_id)


@app.post("/api/feedbacks/{feedback_id}/comments", status_code=201)
def create_comment(feedback_id: str, payload: CommentCreate, user: CurrentUser = Depends(require_area_writer)):
    comment_id, timestamp = str(uuid.uuid4()), now_iso()
    with connection(shared=True) as db:
        require_feedback(db, feedback_id)
        db.execute("INSERT INTO feedback_comments(id,feedback_id,author_id,author_name,body,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                   (comment_id, feedback_id, user.id, user.name, payload.body.strip(), timestamp, timestamp))
        db.execute("UPDATE feedbacks SET updated_at=? WHERE id=?", (timestamp, feedback_id))
        return feedback_record(db, feedback_id)


@app.patch("/api/comments/{comment_id}")
def update_comment(comment_id: str, payload: CommentUpdate, _: CurrentUser = Depends(require_area_writer)):
    with connection(shared=True) as db:
        row = db.execute("SELECT feedback_id FROM feedback_comments WHERE id=?", (comment_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Yorum bulunamadı")
        require_feedback(db, row["feedback_id"])
        timestamp = now_iso()
        db.execute("UPDATE feedback_comments SET body=?,updated_at=? WHERE id=?", (payload.body.strip(), timestamp, comment_id))
        db.execute("UPDATE feedbacks SET updated_at=? WHERE id=?", (timestamp, row["feedback_id"]))
        return feedback_record(db, row["feedback_id"])


@app.post("/api/feedbacks/{feedback_id}/attachments", status_code=201)
async def upload_attachments(feedback_id: str, files: list[UploadFile] = File(...), requestId: str | None = Query(default=None, min_length=1, max_length=128), user: CurrentUser = Depends(require_area_writer)):
    with connection(shared=True) as db:
        require_feedback(db, feedback_id)
    prepared = []
    for upload in files:
        name = (upload.filename or "").strip()
        content_type = (upload.content_type or mimetypes.guess_type(name)[0] or "application/octet-stream").lower()
        suffix = Path(name).suffix.lower()
        video_type = {".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm"}.get(suffix)
        video = video_type is not None and content_type in (video_type, "application/octet-stream")
        document_suffixes = {".doc", ".docx", ".pdf", ".rtf", ".txt", ".odt", ".xls", ".xlsx", ".xlsm", ".xlsb"}
        document_types = {
            "application/msword",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/pdf",
            "application/rtf",
            "text/rtf",
            "text/plain",
            "application/vnd.oasis.opendocument.text",
            "application/vnd.ms-excel",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "application/vnd.ms-excel.sheet.macroenabled.12",
            "application/vnd.ms-excel.sheet.binary.macroenabled.12",
            "application/octet-stream",
        }
        kind = "image" if content_type.startswith("image/") else "voice" if content_type.startswith("audio/") else "document" if video or (suffix in document_suffixes and content_type in document_types) else None
        if kind is None:
            raise HTTPException(status_code=415, detail="Yalnızca görüntü, ses, MP4, MOV, WebM, Excel, Word, PDF, RTF, ODT veya metin belgesi yüklenebilir")
        limit = (50 if kind == "voice" else 25 if kind == "document" else 20) * 1024 * 1024
        content = await upload.read(limit + 1)
        if not content or len(content) > limit:
            raise HTTPException(status_code=413, detail="Dosya boyutu sınırı aşıldı")
        if video:
            valid = (content.startswith(b"\x1a\x45\xdf\xa3") if suffix == ".webm"
                     else len(content) >= 12 and content[4:8] == b"ftyp")
            if not valid:
                raise HTTPException(status_code=415, detail="Video biçimi ile uzantı eşleşmiyor")
            content_type = video_type
        suffix = suffix[:10]
        prepared.append((kind, name or f"{kind}{suffix}", content_type, suffix, content))
    import hashlib
    from . import request_receipts
    identity = {"feedbackId": feedback_id, "files": [
        {"kind": kind, "name": name, "type": content_type, "hash": hashlib.sha256(content).hexdigest()}
        for kind, name, content_type, suffix, content in prepared]}
    written = []
    try:
        with connection(shared=True) as db:
            db.execute("BEGIN IMMEDIATE")
            require_feedback(db, feedback_id)
            receipt = request_receipts.replay(db, user.id, "attachments", requestId, identity)
            if receipt:
                return feedback_record(db, feedback_id)
            for kind, name, content_type, suffix, content in prepared:
                attachment_id, storage_key = str(uuid.uuid4()), f"{uuid.uuid4().hex}{suffix}"
                path = settings.upload_dir / storage_key
                written.append(path)
                path.write_bytes(content)
                timestamp = now_iso()
                db.execute("INSERT INTO feedback_attachments(id,feedback_id,author_id,kind,original_name,content_type,size,storage_key,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                           (attachment_id, feedback_id, user.id, kind, name, content_type, len(content), storage_key, timestamp))
                db.execute("UPDATE feedbacks SET updated_at=? WHERE id=?", (timestamp, feedback_id))
            request_receipts.record(db, user.id, "attachments", requestId, identity, {"id": feedback_id})
            result = feedback_record(db, feedback_id)
        return result
    except BaseException:
        for path in written:
            path.unlink(missing_ok=True)
        raise


@app.get("/api/attachments/{attachment_id}/content")
def attachment_content(attachment_id: str, _: CurrentUser = Depends(current_user)):
    with connection(shared=True) as db:
        row = db.execute("SELECT * FROM feedback_attachments WHERE id=?", (attachment_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Dosya bulunamadı")
        feedback = feedback_record(db, row["feedback_id"])
        if feedback is None or feedback.get("production_area") != production_area.get():
            raise HTTPException(status_code=404, detail="Dosya bulunamadı")
    path = settings.upload_dir / row["storage_key"]
    if not path.exists():
        raise HTTPException(status_code=404, detail="Dosya bulunamadı")
    return FileResponse(path, media_type=row["content_type"], filename=row["original_name"])


@app.delete("/api/attachments/{attachment_id}")
def delete_attachment(attachment_id: str, _: CurrentUser = Depends(require_area_writer)):
    with connection(shared=True) as db:
        row = db.execute("SELECT feedback_id,storage_key FROM feedback_attachments WHERE id=?", (attachment_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Dosya bulunamadı")
        require_feedback(db, row["feedback_id"])
        db.execute("DELETE FROM feedback_attachments WHERE id=?", (attachment_id,))
        db.execute("UPDATE feedbacks SET updated_at=? WHERE id=?", (now_iso(), row["feedback_id"]))
    (settings.upload_dir / row["storage_key"]).unlink(missing_ok=True)
    return {"ok": True}
