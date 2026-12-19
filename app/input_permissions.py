"""Server-owned permissions for shared planning inputs."""
from __future__ import annotations

from copy import deepcopy
import math


class InputPermissionError(ValueError):
    pass


ADMIN_FIELDS = (
    "setupSettings", "processWaitSettings", "flowSettings", "productWeights",
    "rawMaterialSettings", "filterWaitShifts", "filterQualityShifts",
    "filterSingleMachineThreshold",
    "openingStock", "filterInitialStockSetup", "filterMonthlyDeliveryBaselines",
)
PRODUCT_FIELDS = {
    "generalMachine", "eligibleMachines", "alternativeMachines", "inactiveMachineIds",
    "batchSize", "dailyRate", "shiftRate", "parameterDailyRate", "diameter", "setupFamily",
    "moq", "planningInactive", "source", "customer", "targetWarehouse", "shipmentMultiple", "setupScrapPercent", "productionScrapPercent",
}
PLANNER_DOWNSTREAM_PROCESSES = {
    "drilling",
    "deburring",
    "gtm",
    "diameter-grinding",
    "form-grinding",
    "measuring",
    "milling",
    "final-inspection",
    "filter-visual",
}
PLANNER_PROCESS_FIELDS = {"resourcePriority", "inactiveResourceIds", "unitsPerShift"}


def _without(value, fields):
    return {key: item for key, item in value.items() if key not in fields}


def _rows(value, key):
    rows = value or []
    if not isinstance(rows, list) or any(not isinstance(row, dict) or not isinstance(row.get(key), str) for row in rows):
        raise InputPermissionError("Kayıt kimlikleri geçersiz.")
    mapped = {row[key]: row for row in rows}
    if len(mapped) != len(rows):
        raise InputPermissionError("Kayıt kimlikleri tekil olmalıdır.")
    return mapped


def assert_user_configuration(current: dict | None, candidate: dict, *, operational: bool = False) -> None:
    current = current or {}
    for field in ADMIN_FIELDS:
        if current.get(field) != candidate.get(field):
            raise InputPermissionError("Stok, hammadde, SETUP ve akış ayarlarını yalnız yönetici değiştirebilir.")
    if current.get("holidays", []) != candidate.get("holidays", []):
        raise InputPermissionError("Tatil tanımını ve tarihini yalnız yönetici değiştirebilir. Tatil için vardiya ekleyebilirsiniz.")
    machine_fields = {"rates", "shiftFactor"} | ({"currentJob", "availableStart", "operationalAvailableStart"} if operational else set())
    before = _rows(current.get("machines"), "id")
    after = _rows(candidate.get("machines"), "id")
    if list(before) != list(after) or any(_without(row, machine_fields) != _without(after[key], machine_fields) for key, row in before.items()):
        raise InputPermissionError("Tezgah tanımlarını yalnız yönetici değiştirebilir.")
    for key, row in after.items():
        if row.get("shiftFactor") == before[key].get("shiftFactor"):
            continue
        if row.get("shiftFactor") not in (0, 1, 2, 3) or isinstance(row.get("shiftFactor"), bool):
            raise InputPermissionError("Vardiya sayısı 0, 1, 2 veya 3 olmalıdır.")
    is_cubuk_filtre = (candidate.get("productionArea") or current.get("productionArea")) == "cubuk-filtre"
    old_products = _rows(current.get("products"), "product")
    new_products = _rows(candidate.get("products"), "product")
    if any(key not in new_products for key in old_products):
        raise InputPermissionError("Tipi yalnız yönetici silebilir.")
    for key, row in new_products.items():
        previous = old_products.get(key, {"product": key})
        if key not in old_products and row.get("planningInactive") is True:
            raise InputPermissionError("Yalnız kayıtlı bir tip planlamaya kapatılabilir.")
        if _without(previous, PRODUCT_FIELDS) != _without(row, PRODUCT_FIELDS):
            raise InputPermissionError("Proses ve rota parametrelerini yalnız yönetici değiştirebilir.")
        if is_cubuk_filtre:
            old_eligible = previous.get("eligibleMachines") if isinstance(previous.get("eligibleMachines"), list) else []
            old_inactive = set(previous.get("inactiveMachineIds") or [])
            old_active_count = sum(1 for mid in old_eligible if mid not in old_inactive)
            new_eligible = row.get("eligibleMachines") if isinstance(row.get("eligibleMachines"), list) else []
            new_inactive = row.get("inactiveMachineIds")
            if new_inactive is None:
                new_inactive = []
            if not isinstance(new_inactive, list):
                raise InputPermissionError("Pasif tezgah listesi geçersiz.")
            new_active_count = sum(1 for mid in new_eligible if mid not in set(new_inactive))
            if old_active_count >= 1 and new_active_count == 0:
                raise InputPermissionError(f"{key} · Torna için en az bir aktif kaynak kalmalıdır.")
    old_resources = _rows((current.get("processMasterData") or {}).get("resources"), "id")
    previous_master, next_master = deepcopy(current.get("processMasterData")), deepcopy(candidate.get("processMasterData"))
    for master in (previous_master, next_master):
        if isinstance(master, dict):
            for resource in master.get("resources", []):
                resource.pop("defaultShifts", None)
    if isinstance(previous_master, dict) and isinstance(next_master, dict):
        old_master_products = _rows(previous_master.get("products"), "product")
        new_master_products = _rows(next_master.get("products"), "product")
        if list(old_master_products) == list(new_master_products):
            for code, new_product in new_master_products.items():
                old_product = old_master_products[code]
                old_procs = old_product.get("processes")
                new_procs = new_product.get("processes")
                if not isinstance(old_procs, list) or not isinstance(new_procs, list) or len(old_procs) != len(new_procs):
                    continue
                for old_entry, new_entry in zip(old_procs, new_procs):
                    if not isinstance(old_entry, dict) or not isinstance(new_entry, dict):
                        continue
                    process = old_entry.get("process")
                    if process not in PLANNER_DOWNSTREAM_PROCESSES or new_entry.get("process") != process:
                        continue
                    if old_entry == new_entry:
                        continue
                    priority = new_entry.get("resourcePriority")
                    inactive = new_entry.get("inactiveResourceIds")
                    if inactive is None:
                        inactive = []
                    rates = new_entry.get("unitsPerShift")
                    old_rates = old_entry.get("unitsPerShift") if isinstance(old_entry.get("unitsPerShift"), dict) else {}
                    valid_ids = {rid for rid, res in old_resources.items() if res.get("process") == process}
                    if (
                        not isinstance(priority, list)
                        or not priority
                        or len(set(priority)) != len(priority)
                        or any(not isinstance(rid, str) or rid not in valid_ids for rid in priority)
                    ):
                        raise InputPermissionError("İş merkezi önceliği geçerli ve tekrarsız kaynaklardan oluşmalıdır.")
                    if (
                        not isinstance(inactive, list)
                        or len(set(inactive)) != len(inactive)
                        or any(not isinstance(rid, str) or rid not in priority for rid in inactive)
                    ):
                        raise InputPermissionError("Pasif iş merkezleri seçili iş merkezi listesinde yer almalıdır.")
                    is_piston_planner_process = process in ("drilling", "deburring")
                    if not is_piston_planner_process and rates != old_rates:
                        raise InputPermissionError("Bu proses hızlarını (adet / vardiya) yalnız yönetici değiştirebilir.")
                    def _valid_rate(rid, v):
                        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0:
                            return False
                        if v == 0:
                            old_v = old_rates.get(rid)
                            return isinstance(old_v, (int, float)) and not isinstance(old_v, bool) and old_v == 0
                        return True
                    if (
                        not isinstance(rates, dict)
                        or set(rates) != set(priority)
                        or any(not _valid_rate(rid, v) for rid, v in rates.items())
                    ):
                        raise InputPermissionError("Her seçili iş merkezi için pozitif adet / vardiya girilmelidir.")
                    if is_cubuk_filtre:
                        old_priority = old_entry.get("resourcePriority") if isinstance(old_entry.get("resourcePriority"), list) else []
                        old_inactive = set(old_entry.get("inactiveResourceIds") or [])
                        old_active_count = sum(1 for rid in old_priority if rid not in old_inactive)
                        new_active_count = sum(1 for rid in priority if rid not in set(inactive))
                        if old_active_count >= 1 and new_active_count == 0:
                            raise InputPermissionError(f"{code} · {process} için en az bir aktif kaynak kalmalıdır.")
                    allowed_fields = PLANNER_PROCESS_FIELDS if is_piston_planner_process else {"resourcePriority", "inactiveResourceIds"}
                    for field in allowed_fields:
                        old_entry.pop(field, None)
                        new_entry.pop(field, None)
    if previous_master != next_master:
        raise InputPermissionError("Proses, rota ve iş merkezi tanımlarını yalnız yönetici değiştirebilir.")
    for resource in (candidate.get("processMasterData") or {}).get("resources", []):
        if resource.get("defaultShifts") == old_resources.get(resource["id"], {}).get("defaultShifts"):
            continue
        shifts = resource.get("defaultShifts")
        if shifts not in (0, 1, 2, 3) or isinstance(shifts, bool):
            raise InputPermissionError("Vardiya sayısı 0, 1, 2 veya 3 olmalıdır.")
    if current.get("calendarEvents", []) == candidate.get("calendarEvents", []):
        return
    holidays = {int(row["serial"]) for row in current.get("holidays", [])}
    resource_ids = set(after) | set(old_resources)
    old_events = _rows(current.get("calendarEvents"), "id")
    new_events = _rows(candidate.get("calendarEvents"), "id")
    if [row for row in old_events.values() if row.get("kind") != "shift"] != [row for row in new_events.values() if row.get("kind") != "shift"]:
        raise InputPermissionError("Planlı bakımı yalnız yönetici değiştirebilir.")
    def non_holiday_shifts(events):
        projection = {}
        for event in events.values():
            if event.get("kind") != "shift":
                continue
            start, end = event.get("start"), event.get("end")
            shifts = event.get("shiftCount")
            if (not isinstance(start, (int, float)) or not isinstance(end, (int, float))
                    or not math.isfinite(start) or not math.isfinite(end) or end < start or end - start > 3660
                    or (event.get("machineId") not in resource_ids and not any(_without(event, {"id", "start", "end"}) == _without(old, {"id", "start", "end"}) for old in old_events.values())) or not isinstance(event.get("name"), str)
                    or shifts not in (0, 1, 2, 3) or isinstance(shifts, bool)):
                raise InputPermissionError("Tatil vardiyası için geçerli tezgah, tarih ve 0–3 vardiya gereklidir.")
            for day in range(int(start), int(end) + 1):
                if day not in holidays:
                    key = (event["machineId"], day)
                    projection.setdefault(key, []).append(_without(event, {"id", "start", "end"}))
        return projection
    if non_holiday_shifts(old_events) != non_holiday_shifts(new_events):
        raise InputPermissionError("Takvimi yalnız yönetici değiştirebilir. Resmi tatil günlerine vardiya ekleyebilirsiniz.")
