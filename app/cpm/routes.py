"""Authenticated read-only CPM endpoints and dedicated-token collector endpoints."""
from __future__ import annotations

import gzip
import io
import json

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from ..auth import CurrentUser, current_user, require_area_writer
from ..production_area import production_area
from .auto_sync import sync_planning_state_from_cpm_snapshot
from .config import (
    CpmError,
    SUPPORTED_CPM_AREAS,
    is_environment_allowed,
    load_config,
    require_enabled,
    verify_collector_token,
)
from .models import (
    CpmCollectorFailurePayload,
    CpmCollectorHeartbeatPayload,
    CpmPistonSnapshotPayload,
)
from .store import (
    create_refresh_request,
    cycle_history,
    get_latest_snapshot,
    get_status,
    ingest_snapshot,
    record_failure,
    record_heartbeat,
)


router = APIRouter(prefix="/api/cpm", tags=["cpm"])


def _set_no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


def _handle_cpm_error(exc: CpmError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": exc.message})


@router.get("/status")
def cpm_status(response: Response, _: CurrentUser = Depends(current_user)):
    _set_no_store(response)
    config = load_config()
    area = production_area.get()
    if not is_environment_allowed(config):
        return {
            "enabled": False,
            "area": area,
            "supported": area in SUPPORTED_CPM_AREAS,
            "refreshIntervalSeconds": config.refresh_interval_seconds,
            "lastSnapshot": None,
            "lastAttempt": None,
            "activeRequest": None,
            "collector": {
                "online": False,
                "vpnConnected": False,
                "collectorId": None,
                "lastSeenAt": None,
                "intervalSeconds": None,
                "nextScheduledAt": None,
                "lastError": None,
            },
            "serverAutoSync": False,
            "lastAutoSync": None,
        }
    try:
        return get_status(config, area)
    except CpmError as exc:
        raise _handle_cpm_error(exc) from exc


@router.get("/cycle-history")
def cpm_cycle_history(response: Response, product: str = "", _: CurrentUser = Depends(current_user)):
    _set_no_store(response)
    config = load_config()
    try:
        require_enabled(config)
        return cycle_history(config, production_area.get(), product)
    except CpmError as exc:
        raise _handle_cpm_error(exc) from exc


@router.get("/latest")
def cpm_latest(response: Response, user: CurrentUser = Depends(current_user)):
    _set_no_store(response)
    config = load_config()
    area = production_area.get()
    if not is_environment_allowed(config):
        return {
            "status": cpm_status(response, user),
            "snapshot": None,
        }
    try:
        return get_latest_snapshot(config, area)
    except CpmError as exc:
        raise _handle_cpm_error(exc) from exc


@router.get("/piston/latest")
def cpm_piston_latest(response: Response, user: CurrentUser = Depends(current_user)):
    return cpm_latest(response, user)


@router.post("/refresh-request")
def cpm_refresh_request(response: Response, user: CurrentUser = Depends(require_area_writer)):
    _set_no_store(response)
    config = load_config()
    area = production_area.get()
    try:
        require_enabled(config)
        if area not in SUPPORTED_CPM_AREAS:
            raise CpmError("area-not-supported", "Bu üretim alanı için CPM yenilemesi desteklenmiyor.", status_code=400)
        return create_refresh_request(config, area, user.id)
    except CpmError as exc:
        raise _handle_cpm_error(exc) from exc


@router.post("/collector/heartbeat")
def cpm_collector_heartbeat(
    payload: CpmCollectorHeartbeatPayload,
    response: Response,
    x_cpm_collector_token: str | None = Header(default=None, alias="X-CPM-Collector-Token"),
):
    _set_no_store(response)
    config = load_config()
    try:
        verify_collector_token(config, x_cpm_collector_token)
        return record_heartbeat(config, payload)
    except CpmError as exc:
        raise _handle_cpm_error(exc) from exc


MAX_INGEST_DECOMPRESSED_BYTES = 32 * 1024 * 1024  # 32 MiB hard cap against zip bombs


def _decode_ingest_body(raw: bytes, content_encoding: str | None) -> bytes:
    encoding = (content_encoding or "").strip().lower()
    if encoding in {"", "identity"}:
        if len(raw) > MAX_INGEST_DECOMPRESSED_BYTES:
            raise CpmError("payload-too-large", "CPM snapshot gövdesi izin verilen sınırı aşıyor.", status_code=413)
        return raw
    if encoding != "gzip":
        raise CpmError("unsupported-encoding", f"Desteklenmeyen Content-Encoding: {encoding}", status_code=415)
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(raw), mode="rb") as gz:
            decompressed = gz.read(MAX_INGEST_DECOMPRESSED_BYTES + 1)
    except OSError as exc:
        raise CpmError("invalid-gzip", "Sıkıştırılmış CPM snapshot gövdesi çözülemedi.", status_code=400) from exc
    if len(decompressed) > MAX_INGEST_DECOMPRESSED_BYTES:
        raise CpmError("payload-too-large", "Sıkıştırılmış CPM snapshot gövdesi izin verilen sınırı aşıyor.", status_code=413)
    return decompressed


@router.post("/collector/ingest")
async def cpm_collector_ingest(
    request: Request,
    response: Response,
    x_cpm_collector_token: str | None = Header(default=None, alias="X-CPM-Collector-Token"),
):
    _set_no_store(response)
    config = load_config()
    try:
        verify_collector_token(config, x_cpm_collector_token)
        raw_body = _decode_ingest_body(await request.body(), request.headers.get("content-encoding"))
        try:
            payload = CpmPistonSnapshotPayload.model_validate_json(raw_body)
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail=json.loads(exc.json())) from exc
        ingested = ingest_snapshot(config, payload)
        auto_sync = await run_in_threadpool(
            sync_planning_state_from_cpm_snapshot,
            config,
            payload,
            ingested["snapshotId"],
        )
        return {**ingested, "autoSync": auto_sync}
    except CpmError as exc:
        raise _handle_cpm_error(exc) from exc


@router.post("/collector/failure")
def cpm_collector_failure(
    payload: CpmCollectorFailurePayload,
    response: Response,
    x_cpm_collector_token: str | None = Header(default=None, alias="X-CPM-Collector-Token"),
):
    _set_no_store(response)
    config = load_config()
    try:
        verify_collector_token(config, x_cpm_collector_token)
        return record_failure(config, payload)
    except CpmError as exc:
        raise _handle_cpm_error(exc) from exc
