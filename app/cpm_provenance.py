"""Strict validation for optional CPM field provenance metadata."""
from __future__ import annotations

from datetime import datetime
import math


_VALID_SOURCES = frozenset({"cpm-auto", "cpm-assisted", "manual"})
_PROVENANCE_KEYS = frozenset({"source", "cpmCapturedAt", "cpmValue", "manualEditedAt", "manualEditedBy", "previousManualEntry"})
_PREVIOUS_KEYS = frozenset({"value", "enteredAt", "enteredBy", "note", "supersededAt"})


def _valid_scalar(value: object) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return math.isfinite(value)
    if isinstance(value, str):
        return len(value) <= 200
    return False


def is_valid_iso_timestamp(value: object) -> bool:
    if not isinstance(value, str) or not value or len(value) > 64:
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None


def validate_cpm_provenance(value: object) -> None:
    if not isinstance(value, dict) or not set(value).issubset(_PROVENANCE_KEYS):
        raise ValueError("CPM kaynak bilgisi geçersiz.")
    if value.get("source") not in _VALID_SOURCES:
        raise ValueError("CPM kaynak türü geçersiz.")
    if "cpmCapturedAt" in value and not is_valid_iso_timestamp(value["cpmCapturedAt"]):
        raise ValueError("CPM okuma zamanı geçersiz.")
    if "cpmValue" in value and not _valid_scalar(value["cpmValue"]):
        raise ValueError("CPM kaynak değeri geçersiz.")
    if "manualEditedAt" in value and not is_valid_iso_timestamp(value["manualEditedAt"]):
        raise ValueError("Manuel düzenleme zamanı geçersiz.")
    if "manualEditedBy" in value and (not isinstance(value["manualEditedBy"], str) or len(value["manualEditedBy"]) > 120):
        raise ValueError("Manuel düzenleyen bilgisi geçersiz.")
    if "previousManualEntry" in value:
        prev = value["previousManualEntry"]
        if not isinstance(prev, dict) or not set(prev).issubset(_PREVIOUS_KEYS):
            raise ValueError("Önceki manuel giriş bilgisi geçersiz.")
        if not _valid_scalar(prev.get("value")) or not is_valid_iso_timestamp(prev.get("enteredAt")):
            raise ValueError("Önceki manuel giriş değeri veya zamanı geçersiz.")
        if "supersededAt" in prev and not is_valid_iso_timestamp(prev["supersededAt"]):
            raise ValueError("Önceki manuel giriş değişim zamanı geçersiz.")
        if "enteredBy" in prev and (not isinstance(prev["enteredBy"], str) or len(prev["enteredBy"]) > 120):
            raise ValueError("Önceki manuel giriş kullanıcı bilgisi geçersiz.")
        if "note" in prev and (not isinstance(prev["note"], str) or len(prev["note"]) > 200):
            raise ValueError("Önceki manuel giriş notu geçersiz.")
