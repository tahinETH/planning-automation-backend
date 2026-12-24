"""Authoritative report snapshots. Python formats; the shared TS domain runtime calculates."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from .auth import CurrentUser
from .collaboration import get_scenario, run_domain
from .cpm.config import CpmError, is_environment_allowed, load_config
from .cpm.store import get_latest_snapshot
from .database import planning_state
from .production_area import production_area
from .models import DeliveryPlanPayload
from .node_runtime import NodeRuntimeError, run_node_runtime

RUNTIME = Path(__file__).resolve().parents[1] / "runtime" / "delivery-runtime.cjs"
MAX_INPUT = 16 * 1024 * 1024
MAX_OUTPUT = 4 * 1024 * 1024
RUNTIME_TIMEOUT = 20


class DeliveryReportError(ValueError):
    def __init__(self, message: str, status: int = 422):
        super().__init__(message)
        self.status = status


def _turning_snapshot(seed: dict) -> dict | None:
    """Read server-owned Piston evidence. Never send the collector payload to the client."""
    if production_area.get() != "torna" or seed.get("productionArea") == "cubuk-filtre":
        return None
    orders = {str(b.get("workOrder") or "").strip() for b in seed.get("manualBatches") or [] if isinstance(b, dict)}
    balances = {str(lot.get("workOrder") or "").strip() for lot in seed.get("wipLots") or []
                if isinstance(lot, dict) and lot.get("stage") in ("delivery-ready", "on-hold")}
    balances.discard("")
    orders.update(balances)
    orders.discard("")
    if not orders:
        return None
    config = load_config()
    if not is_environment_allowed(config):
        return None
    try:
        snapshot = get_latest_snapshot(config, "torna")["snapshot"]
    except CpmError as exc:
        raise DeliveryReportError("CPM verisi okunamadı. Teslimat önizlemesini yenileyin.", 503) from exc
    if not snapshot or snapshot.get("area") != "torna":
        return None
    fields = ("uretimNo", "product", "orderStatus", "currentStage", "turningProducedQty", "turningGoodQty",
              "turningTotalProducedQty", "turningScrapQty", "turningLastRunAt")
    # Include conflicting document owners even outside the plan. Omit unrelated CPM details.
    def number(w):
        return str(w.get("uretimNo") or "").strip()

    def lines(w):
        return {str(doc.get("lineId") or "").strip() for doc in w.get("warehouse145hDocuments") or []}

    referenced = {line for w in snapshot["workOrders"] if number(w) in balances for line in lines(w) if line}
    selected = []
    for w in snapshot["workOrders"]:
        related = bool(referenced.intersection(lines(w)))
        if number(w) not in orders and not related:
            continue
        row = {k: w.get(k) for k in fields}
        if number(w) in balances or related:
            for key in ("warehouse145hDocuments", "warehouse145hStatus", "otherStockMovements"):
                row[key] = w.get(key)
            stage_fields = ("workCenterCode", "goodQty", "scrapQty", "totalProducedQty", "lastRunAt")
            row["stages"] = [
                {k: stage.get(k) for k in stage_fields if k == "workCenterCode" or stage.get(k) is not None}
                for stage in w.get("stages") or []
                if stage.get("workCenterCode") in ("040", "060", "290")
            ]
        selected.append(row)
    return {"area": "torna", "capturedAt": snapshot["capturedAt"], "workOrders": selected}


def run_delivery_runtime(seed: dict, scope: dict, today: str) -> tuple[dict, str]:
    runtime_payload = {"seed": seed, "range": {key: scope[key] for key in ("startDate", "endDate")}, "today": today, "turningSnapshot": _turning_snapshot(seed)}
    if scope.get("excludeHeld"):
        runtime_payload["excludeHeld"] = True
    if scope.get("manualDates"):
        runtime_payload["manualDates"] = scope["manualDates"]
    if scope.get("granularity") is not None:
        runtime_payload["granularity"] = scope["granularity"]
    try:
        report, engine = run_node_runtime(
            RUNTIME,
            runtime_payload,
            max_input=MAX_INPUT,
            max_output=MAX_OUTPUT,
            timeout=RUNTIME_TIMEOUT,
            max_old_space_mb=256,
        )
    except NodeRuntimeError as error:
        if error.code == "manifest":
            raise DeliveryReportError("Teslimat hesaplama bileşeni hazır değil. Sistem yöneticisine bildirin.", 503) from error
        if error.code == "input_limit":
            raise DeliveryReportError("Üretim verisi teslimat hesaplama sınırını aşıyor.", 413) from error
        if error.code == "output_limit":
            raise DeliveryReportError("Teslimat hesaplama çıktısı sınırı aşıyor.", 503) from error
        raise DeliveryReportError("Teslimat hesabı tamamlanamadı. Plan değişmedi; tekrar deneyin.", 503) from error
    if not isinstance(report, dict) or not isinstance(report.get("error"), str) or type(report.get("complete")) is not bool:
        raise DeliveryReportError("Teslimat hesabı geçersiz çıktı üretti.", 503)
    if report["error"] or report.get("payload") is None:
        raise DeliveryReportError(report["error"] or "Teslimat raporu hesaplanamadı.")
    try:
        report["payload"] = DeliveryPlanPayload.model_validate(report["payload"]).model_dump()
        if not isinstance(report["undated"], list) or type(report["undatedQuantity"]) is not int or report["undatedQuantity"] < 0:
            raise ValueError("invalid completeness")
        if report["complete"] != (len(report["undated"]) == 0):
            raise ValueError("invalid completeness")
    except (ValueError, KeyError, TypeError):
        raise DeliveryReportError("Teslimat hesabı doğrulanamadı.", 503)
    return report, engine


def _load_scenario_for_report(scenario_id: str, scenario_revision: int, user: CurrentUser | None) -> dict:
    if user is None:
        raise DeliveryReportError("Kişisel taslak teslimat raporu için oturum gerekli.", 401)
    try:
        scenario = get_scenario(scenario_id, user)
    except HTTPException as error:
        raise DeliveryReportError(str(error.detail), error.status_code) from error
    if scenario.get("revision") != scenario_revision:
        raise DeliveryReportError("Kişisel taslak değişti. Güncel taslakla teslimat önizlemesini yenileyin.", 409)
    return scenario


def report_snapshot(
    expected_revision: str,
    scope: dict,
    calculation_date: str | None = None,
    *,
    scenario_id: str | None = None,
    scenario_revision: int | None = None,
    user: CurrentUser | None = None,
) -> dict:
    state = planning_state()
    if not state or not state.get("seed"):
        raise DeliveryReportError("Önce ortak üretim planını kaydedin.", 409)
    if state["updatedAt"] != expected_revision:
        raise DeliveryReportError("Ortak plan değişti. Güncel veriyi yükleyip teslimat önizlemesini yenileyin.", 409)
    today = datetime.now(ZoneInfo("Europe/Istanbul")).date().isoformat()
    if calculation_date is not None and calculation_date != today:
        raise DeliveryReportError("Hesaplama günü değişti. Teslimat önizlemesini yenileyin.", 409)
    scenario = None
    seed_for_report = state["seed"]
    if scenario_id is not None:
        assert scenario_revision is not None
        scenario = _load_scenario_for_report(scenario_id, scenario_revision, user)
        try:
            composed = run_domain({
                "action": "compose",
                "draft": scenario["seed"],
                "seed": state["seed"],
                "worldChanged": scenario.get("worldRevision") != expected_revision,
            })
        except HTTPException as error:
            raise DeliveryReportError(str(error.detail), error.status_code) from error
        seed_for_report = composed["seed"]
    report, engine = run_delivery_runtime(seed_for_report, scope, today)
    canonical_payload = {"revision": expected_revision, "engine": engine, "today": today, "scope": scope, "report": report}
    if scenario is not None:
        canonical_payload["scenarioId"] = scenario["id"]
        canonical_payload["scenarioRevision"] = scenario["revision"]
    canonical = json.dumps(canonical_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    digest = hashlib.sha256(canonical.encode()).hexdigest()
    current = planning_state()
    if not current or current["updatedAt"] != expected_revision:
        raise DeliveryReportError("Hesaplama sırasında ortak plan değişti. Önizlemeyi yenileyin.", 409)
    if scenario is not None:
        _load_scenario_for_report(scenario_id, scenario_revision, user)
    result = {"revision": expected_revision, "engineVersion": engine, "calculationDate": today,
              "calculatedAt": datetime.now(timezone.utc).isoformat(), "digest": digest, "report": report}
    if scenario is not None:
        result["scenarioId"] = scenario["id"]
        result["scenarioRevision"] = scenario["revision"]
        result["scenarioName"] = scenario["name"]
    return result
