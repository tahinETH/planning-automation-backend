#!/usr/bin/env python3
"""Read-only Piston CPM collector: 15-minute schedule + on-demand UI refresh polling.

Connects to SQL Server SELSA_17 via TLS 1.2 with exact SHA-256 certificate pinning
and posts bounded Piston snapshots to the Planning Automation backend using a
dedicated X-CPM-Collector-Token header. Never writes to SQL Server and never
mutates Planning Automation's operational planning databases.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import date, datetime, timedelta
import gzip
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import ssl
import subprocess
import sys
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

ISTANBUL = ZoneInfo("Europe/Istanbul")
DEFAULT_SQL_SERVER = "192.168.16.111"
DEFAULT_SQL_PORT = 1433
DEFAULT_SQL_DATABASE = "SELSA_17"
DEFAULT_CERT_PIN = "4901cc483d58f14e61dd2f7a932fb1ff2fc6a25f87b2c741d0e70e0cbd5bac51"
DEFAULT_INTERVAL_SECONDS = 900  # 15 minutes
DEFAULT_HEARTBEAT_SECONDS = 15
DEFAULT_COLLECTOR_ID = "mac-vpn-collector"
WORK_ORDER_LOOKBACK_DAYS = 45
# Match rawMaterialCatalog in the Piston report. This script runs standalone on the LAN.
PISTON_CATALOG_CODES = (
    "Z170004", "Z170007", "Z170008", "Z170009", "Z170010",
    "Z170011", "Z170012", "Z170016", "Z170018", "Z170019",
)
STOPPAGE_LOOKBACK_DAYS = 7
NON_PISTON_ACTIVITY_LOOKBACK_DAYS = 7
CALLOFF_LOOKBACK_DAYS = 14
MAX_WORK_ORDERS = 1200
MAX_ROUTE_STEPS = 4000
MAX_MACHINE_STOPPAGES = 500
MAX_SHIFT_ROSTER = 500
MAX_CALLOFF_RELEASES = 1000
MAX_NON_PISTON_ACTIVITIES = 200

VALID_AREAS = ("torna", "cubuk-filtre")
EXCLUDED_SCRAP_DEPOTS = frozenset({"ISK", "149"})
PISTON_ROUTE_WORK_CENTERS = ("010", "040", "060", "160", "290")
PISTON_DOWNSTREAM_MACHINE_WORK_CENTERS = ("040", "060", "290")
STAGE_ORDER = {"010": 1, "040": 2, "060": 3, "160": 4, "290": 5}
FILTER_STAGE_ORDER = {
    "011": 1,
    "013": 2,
    "010": 3,
    "021": 4,
    "031": 5,
    "032": 6,
    "180": 7,
    "190": 8,
    "020": 9,
    "060": 10,
    "080": 11,
    "120": 12,
    "130": 13,
    "160": 14,
    "161": 15,
    "162": 16,
    "101": 17,
    "111": 18,
    "290": 19,
    "291": 20,
    "292": 21,
    "300": 22,
}
_FILTER_TURNING_CODES = ("011", "013", "010")
_FILTER_FORM_FRONT_VERSIONS = frozenset({"010", "011", "013", "021", "031"})
_FILTER_MILL_FRONT_VERSIONS = frozenset({"032", "180", "190", "020", "060", "080"})
_FILTER_VISUAL_FRONT_VERSIONS = frozenset({"120", "130", "160", "161", "162", "101", "111"})
_FILTER_COMPLETED_VERSIONS = frozenset({"", "290", "291", "292", "300"})
_FILTER_STAGE_GROUPS: tuple[tuple[tuple[str, ...], str, str], ...] = (
    (("011", "013", "010"), "not-started", "turning-in-progress"),
    (("021",), "gtm-queue", "gtm-in-progress"),
    (("031",), "diameter-grinding-queue", "diameter-grinding-in-progress"),
    (("032",), "form-grinding-queue", "form-grinding-in-progress"),
    (("180", "190"), "measuring-queue", "measuring-in-progress"),
    (("020", "060", "080"), "milling-queue", "milling-in-progress"),
    (("120",), "fason-heat-treatment", "fason-heat-treatment"),
    (("130",), "fason-phosphate", "fason-phosphate"),
    (("160", "161", "162"), "washing-queue", "washing-in-progress"),
    (("101", "111"), "final-inspection-queue", "final-inspection-in-progress"),
    (("290", "291", "292"), "filter-visual-queue", "filter-visual-in-progress"),
    (("300",), "filter-completed", "filter-completed"),
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [cpm-collector] %(levelname)s %(message)s",
)
logger = logging.getLogger("cpm-collector")


def _load_dotenv_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in {"'", '"'}:
            val = val[1:-1]
        values[key] = val
    return values


def _resolve_runtime_paths(cert_path_arg: str | None, openssl_conf_arg: str | None) -> tuple[Path, Path, Path]:
    # The IT service can install this script in a shallow Windows or Linux path.
    script_dir = Path(__file__).resolve().parent
    workspace_root = script_dir.parent.parent.parent
    fallback_runtime = workspace_root / "work" / "staging-cpm-data-20261115" / "runtime"
    if not fallback_runtime.is_dir():
        fallback_runtime = script_dir / "runtime"
    if not fallback_runtime.is_dir() and sys.platform == "darwin":
        fallback_runtime = Path.home() / "Developer/planning-automation/work/staging-cpm-data-20261115/runtime"

    cert_path = Path(cert_path_arg or os.getenv("CPM_SQL_CERT_FILE") or (fallback_runtime / "sql-server-observed-cert.pem")).resolve()
    openssl_conf = Path(openssl_conf_arg or os.getenv("CPM_OPENSSL_CONF") or (fallback_runtime / "openssl-cpm-test.cnf")).resolve()
    empty_ca_dir = Path(os.getenv("CPM_EMPTY_CA_DIR") or (fallback_runtime / "empty-ca-dir")).resolve()
    return cert_path, openssl_conf, empty_ca_dir


def _check_vpn_route(sql_host: str) -> bool:
    if sys.platform == "darwin":
        try:
            output = subprocess.check_output(["/sbin/route", "-n", "get", sql_host], text=True, timeout=5)
        except Exception:
            return False
        return any(line.strip().startswith("interface: ppp") for line in output.splitlines())
    if sys.platform.startswith("linux"):
        try:
            output = subprocess.check_output(["ip", "route", "get", sql_host], text=True, timeout=5)
        except Exception:
            return False
        return " dev ppp" in f" {output}"
    return True


def _safe_error(exc: Exception, secrets: tuple[str, ...]) -> str:
    text = f"{type(exc).__name__}: {exc}"
    for secret in secrets:
        if secret:
            text = text.replace(secret, "[redacted]")
    return text[:450]


def _decode_cn(raw: bytes) -> str:
    if b"\x00" in raw:
        try:
            return raw.decode("utf-16-be")
        except UnicodeDecodeError:
            pass
    return raw.decode("utf-8", errors="replace")


def _is_sql_fallback_cert(cert) -> bool:
    try:
        subj = {_decode_cn(k): _decode_cn(v) for k, v in cert.get_subject().get_components()}
        iss = {_decode_cn(k): _decode_cn(v) for k, v in cert.get_issuer().get_components()}
    except Exception:
        return False
    return subj.get("CN") == "SSL_Self_Signed_Fallback" and iss.get("CN") == "SSL_Self_Signed_Fallback"


def _connect_pinned_tds(
    *,
    server: str,
    port: int,
    database: str,
    user: str,
    password: str,
    cert_path: Path,
    openssl_conf: Path,
    empty_ca_dir: Path,
    expected_pin: str,
    strict_cert_pin: bool = False,
):
    if strict_cert_pin:
        if not cert_path.is_file():
            raise RuntimeError(f"SQL sertifika dosyası bulunamadı: {cert_path}")
        observed_pin = hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert_path.read_text(encoding="utf-8"))).hexdigest()
        if observed_pin != expected_pin:
            raise RuntimeError("Onaylı SQL sertifika parmak izi uyuşmuyor.")

    prev_env = {
        key: os.environ.get(key)
        for key in ("OPENSSL_CONF", "SSL_CERT_FILE", "SSL_CERT_DIR")
    }
    if openssl_conf.is_file():
        os.environ["OPENSSL_CONF"] = str(openssl_conf)
    if cert_path.is_file():
        os.environ["SSL_CERT_FILE"] = str(cert_path)
    if empty_ca_dir.is_dir():
        os.environ["SSL_CERT_DIR"] = str(empty_ca_dir)

    from OpenSSL import SSL, crypto
    import pytds
    from pytds import tls

    logging.getLogger("pytds").setLevel(logging.CRITICAL)

    def cert_fp(cert) -> str:
        return hashlib.sha256(crypto.dump_certificate(crypto.FILETYPE_ASN1, cert)).hexdigest()

    def is_trusted_cert(cert) -> bool:
        if cert_fp(cert) == expected_pin:
            return True
        if not strict_cert_pin and _is_sql_fallback_cert(cert):
            return True
        return False

    seen = {"verified": False}

    def verify(_connection, cert, _error_number, depth, ok):
        if depth != 0:
            return False
        if strict_cert_pin:
            trusted = bool(ok and cert_fp(cert) == expected_pin)
        else:
            trusted = is_trusted_cert(cert)
        seen["verified"] = trusted
        return trusted

    def create_ctx(cafile: str):
        ctx = SSL.Context(SSL.TLS_CLIENT_METHOD)
        ctx.set_min_proto_version(SSL.TLS1_2_VERSION)
        ctx.set_max_proto_version(SSL.TLS1_2_VERSION)
        ctx.set_cipher_list(b"ECDHE-RSA-AES256-SHA384:@SECLEVEL=0")
        if cafile and Path(cafile).is_file():
            ctx.load_verify_locations(cafile=cafile)
        ctx.set_verify(SSL.VERIFY_PEER, verify)
        return ctx

    old_ctx, old_host = tls.create_context, tls.validate_host
    tls.create_context = create_ctx
    tls.validate_host = lambda cert, name: is_trusted_cert(cert)
    try:
        conn = pytds.connect(
            server=server,
            port=port,
            database=database,
            user=user,
            password=password,
            cafile=str(cert_path),
            validate_host=True,
            enc_login_only=False,
            readonly=True,
            autocommit=False,
            login_timeout=10,
            timeout=30,
            disable_connect_retry=True,
            appname="PlanningAutomation CPM Piston Collector",
        )
        if not seen["verified"]:
            conn.close()
            raise RuntimeError("SQL sunucu TLS sertifikası doğrulanamadı.")
        return conn
    finally:
        tls.create_context, tls.validate_host = old_ctx, old_host
        for key, prev_val in prev_env.items():
            if prev_val is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = prev_val


def _query(conn, sql: str, params: tuple | None = None) -> list[tuple]:
    with conn.cursor() as cur:
        if params is None:
            cur.execute("SET NOCOUNT ON; " + sql)
        else:
            cur.execute("SET NOCOUNT ON; " + sql, params)
        if not cur.description:
            return []
        return cur.fetchall()


def _f(value: Any) -> float:
    return 0.0 if value is None else float(value)


def _stage_good_qty(stage: dict[str, Any]) -> float:
    if stage.get("goodQty") is not None:
        return max(0.0, float(stage["goodQty"]))
    return max(0.0, float(stage.get("producedQty", 0.0)))


def _stage_total_qty(stage: dict[str, Any]) -> float:
    if stage.get("totalProducedQty") is not None:
        return max(0.0, float(stage["totalProducedQty"]))
    return max(0.0, float(stage.get("producedQty", 0.0)))


def _is_stage_done(stage: dict[str, Any]) -> bool:
    good_qty = _stage_good_qty(stage)
    target_qty = float(stage.get("targetQty", 0.0))
    return stage["opStatus"] == 20 or (
        target_qty > 0 and good_qty >= target_qty
    )


def _is_stage_active(stage: dict[str, Any]) -> bool:
    return (
        _stage_good_qty(stage) > 0
        or _stage_total_qty(stage) > 0
        or stage["opStatus"] in (10, 20)
    )


def _derive_wo_stage(stages: list[dict[str, Any]]) -> str:
    by_wc = {s["workCenterCode"]: s for s in stages}
    s290 = by_wc.get("290")
    s160 = by_wc.get("160")
    s060 = by_wc.get("060")
    s040 = by_wc.get("040")
    s010 = by_wc.get("010")

    if s290 and _is_stage_done(s290):
        return "gkm-completed"
    if s290 and _is_stage_active(s290):
        return "gkm-in-progress"
    if s160 and _is_stage_done(s160):
        return "gkm-queue"
    if s160 and _is_stage_active(s160):
        return "washing-in-progress"
    if s060 and _is_stage_done(s060):
        return "washing-queue" if s160 else "gkm-queue"
    if s060 and _is_stage_active(s060):
        return "deburring-in-progress"
    if s040 and _is_stage_done(s040):
        return "deburring-queue" if s060 else ("washing-queue" if s160 else "gkm-queue")
    if s040 and _is_stage_active(s040):
        return "drilling-in-progress"
    if s010 and _is_stage_done(s010):
        return "drilling-queue"
    if s010 and _is_stage_active(s010):
        return "turning-in-progress"
    return "not-started"


def _derive_filter_wo_stage(stages: list[dict[str, Any]]) -> str:
    by_wc: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for stage in stages:
        by_wc[stage["workCenterCode"]].append(stage)

    present: list[tuple[tuple[str, ...], str, str, list[dict[str, Any]]]] = []
    for codes, queue_stage, in_progress_stage in _FILTER_STAGE_GROUPS:
        grp_stages: list[dict[str, Any]] = []
        for code in codes:
            grp_stages.extend(by_wc.get(code, ()))
        if grp_stages:
            present.append((codes, queue_stage, in_progress_stage, grp_stages))

    for idx in range(len(present) - 1, -1, -1):
        codes, _queue_stage, in_progress_stage, grp_stages = present[idx]
        all_done = all(_is_stage_done(s) for s in grp_stages)
        any_active = any(_is_stage_active(s) for s in grp_stages)
        if codes == ("300",) and any_active:
            return "filter-completed"
        if codes == ("290", "291", "292"):
            if all_done:
                return "filter-completed"
            if any_active:
                return "filter-visual-in-progress"
            continue
        if all_done:
            if idx + 1 < len(present):
                return present[idx + 1][1]
            group_idx = next(
                (g_i for g_i, g in enumerate(_FILTER_STAGE_GROUPS) if g[0] == codes),
                len(_FILTER_STAGE_GROUPS) - 1,
            )
            if group_idx + 1 < len(_FILTER_STAGE_GROUPS):
                return _FILTER_STAGE_GROUPS[group_idx + 1][1]
            return "filter-completed"
        if any_active:
            return in_progress_stage

    return "not-started"


def _derive_filter_fason_qtys(stages: list[dict[str, Any]], current_stage: str) -> tuple[float, float]:
    s120 = next((s for s in stages if s["workCenterCode"] == "120"), None)
    s130 = next((s for s in stages if s["workCenterCode"] == "130"), None)
    if current_stage == "fason-phosphate" and s130 is not None:
        return s130["targetQty"], s130["producedQty"]
    if s120 is not None and (
        s120["opStatus"] in (10, 20) or s120["producedQty"] > 0 or current_stage == "fason-heat-treatment"
    ):
        return s120["targetQty"], s120["producedQty"]
    if s130 is not None and (s130["opStatus"] in (10, 20) or s130["producedQty"] > 0):
        return s130["targetQty"], s130["producedQty"]
    return 0.0, 0.0


def _fmt_iso_local(dt_val: Any) -> str | None:
    if dt_val is None:
        return None
    if isinstance(dt_val, datetime):
        if dt_val.year < 2000:
            return None
        return dt_val.replace(tzinfo=ISTANBUL).isoformat()
    text = str(dt_val).strip()
    return text or None


def _classify_product_stock_depot(rec: dict[str, Any], depo_s: str, ver_s: str, q_val: float, is_filter: bool) -> None:
    if not is_filter:
        if depo_s == "320" and ver_s == "010":
            rec["drillingQueueQty"] = round(rec["drillingQueueQty"] + q_val, 4)
        elif depo_s == "320" and ver_s == "040":
            rec["deburringQueueQty"] = round(rec["deburringQueueQty"] + q_val, 4)
        elif depo_s == "196" and ver_s == "160":
            rec["gkmQueueQty"] = round(rec["gkmQueueQty"] + q_val, 4)
        elif depo_s == "196" and ver_s == "":
            rec["gkmCompletedQty"] = round(rec["gkmCompletedQty"] + q_val, 4)
        elif depo_s == "145":
            rec["finishedWarehouseQty"] = round(rec["finishedWarehouseQty"] + q_val, 4)
        elif depo_s == "800":
            rec["consignmentQty"] = round(rec["consignmentQty"] + q_val, 4)
        return

    if depo_s == "230":
        if ver_s in _FILTER_FORM_FRONT_VERSIONS:
            rec["formFrontQueueQty"] = round(rec["formFrontQueueQty"] + q_val, 4)
        elif ver_s in _FILTER_MILL_FRONT_VERSIONS:
            rec["millFrontQueueQty"] = round(rec["millFrontQueueQty"] + q_val, 4)
        elif ver_s in _FILTER_VISUAL_FRONT_VERSIONS:
            rec["filterVisualFrontQty"] = round(rec["filterVisualFrontQty"] + q_val, 4)
        elif ver_s in _FILTER_COMPLETED_VERSIONS:
            rec["filterCompletedQty"] = round(rec["filterCompletedQty"] + q_val, 4)
    elif depo_s == "196":
        if ver_s in _FILTER_COMPLETED_VERSIONS:
            rec["filterCompletedQty"] = round(rec["filterCompletedQty"] + q_val, 4)
        else:
            rec["filterVisualFrontQty"] = round(rec["filterVisualFrontQty"] + q_val, 4)
    elif depo_s == "960":
        rec["fasonHeatTreatmentQty"] = round(rec["fasonHeatTreatmentQty"] + q_val, 4)
    elif depo_s == "145":
        rec["finishedWarehouseQty"] = round(rec["finishedWarehouseQty"] + q_val, 4)
    elif depo_s == "800":
        rec["consignmentQty"] = round(rec["consignmentQty"] + q_val, 4)


def _combine_sql_dt(d_val: Any, t_val: Any) -> str | None:
    if isinstance(d_val, datetime) and d_val.year >= 2000:
        if isinstance(t_val, datetime):
            return _fmt_iso_local(d_val.replace(hour=t_val.hour, minute=t_val.minute, second=t_val.second))
        return _fmt_iso_local(d_val)
    return None


def _query_urtrko_turning_machine_outputs(
    conn,
    wo_ids: list[str],
    turning_codes: tuple[str, ...],
) -> dict[str, list[dict[str, Any]]]:
    """Aggregate URTRKO turning outputs per URETIMNO + KAYNAKKOD without failing on schema variance."""
    if not wo_ids or not turning_codes:
        return {}
    outputs_by_wo: dict[str, list[dict[str, Any]]] = defaultdict(list)
    try:
        col_rows = _query(
            conn,
            """
            SELECT COLUMN_NAME
            FROM INFORMATION_SCHEMA.COLUMNS WITH (NOLOCK)
            WHERE TABLE_SCHEMA='dbo' AND TABLE_NAME='URTRKO'
            """,
        )
        cols = {str(r[0]).strip().upper() for r in col_rows if r and r[0]}
        qty_col = next((c for c in ("MIKTAR", "OPMIKTAR", "URETIMMIKTAR", "SAGLAMMIKTAR") if c in cols), None)
        scrap_col = next((c for c in ("FIREMIKTAR", "OPFIREMIKTAR", "HURDAMIKTAR") if c in cols), None)
        if not qty_col:
            return {}
        has_work_center = "ISMERKEZKOD" in cols
        qty_expr = f"SUM(ISNULL(o.{qty_col}, 0))"
        scrap_expr = f"SUM(ISNULL(o.{scrap_col}, 0))" if scrap_col else "0"
        wc_ph = ",".join(["%s"] * len(turning_codes))
        wc_join = "" if has_work_center else "JOIN dbo.URTROT r WITH (NOLOCK) ON r.SIRKETNO=o.SIRKETNO AND r.EVRAKTIP=o.EVRAKTIP AND r.EVRAKNO=o.EVRAKNO AND r.OPERASYONNO=o.OPERASYONNO"
        wc_col = "o.ISMERKEZKOD" if has_work_center else "r.ISMERKEZKOD"

        for start in range(0, len(wo_ids), 250):
            chunk = wo_ids[start : start + 250]
            wph = ",".join(["%s"] * len(chunk))
            rkh_scrap_by_wo_machine: dict[tuple[str, str], float] = {}
            try:
                rkh_rows = _query(
                    conn,
                    f"""
                    SELECT h.URETIMNO, LTRIM(RTRIM(h.KAYNAKKOD)) AS KAYNAKKOD,
                           SUM(ISNULL(h.MIKTAR, 0)) AS SCRAP_QTY
                    FROM dbo.URTRKH h WITH (NOLOCK)
                    WHERE h.SIRKETNO='17' AND h.EVRAKTIP=54
                          AND h.URETIMNO IN ({wph})
                          AND ISNULL(LTRIM(RTRIM(h.KAYNAKKOD)), '') <> ''
                          AND h.ISMERKEZKOD IN ({wc_ph})
                    GROUP BY h.URETIMNO, LTRIM(RTRIM(h.KAYNAKKOD))
                    """,
                    tuple(chunk) + tuple(turning_codes),
                )
                for rkh_uo, rkh_mc, rkh_qty in rkh_rows:
                    key = (str(rkh_uo).strip(), str(rkh_mc).strip())
                    if key[0] and key[1]:
                        rkh_scrap_by_wo_machine[key] = max(0.0, round(_f(rkh_qty), 4))
            except Exception as rkh_exc:
                logger.debug("URTRKH per-machine turning scrap aggregation skipped: %s", rkh_exc)

            rows = _query(
                conn,
                f"""
                SELECT o.URETIMNO, LTRIM(RTRIM(o.KAYNAKKOD)) AS KAYNAKKOD,
                       ISNULL(u.KAYNAKAD, ''), ISNULL(u.LKOD1, ''),
                       {qty_expr} AS PROD_QTY, {scrap_expr} AS SCRAP_QTY, COUNT(*) AS RUN_CNT,
                       MAX(o.BITTARIH) AS MAX_BITTARIH, MAX(o.BITTARIHSAAT) AS MAX_BITTARIHSAAT
                FROM dbo.URTRKO o WITH (NOLOCK)
                {wc_join}
                LEFT JOIN dbo.URTKYN u WITH (NOLOCK) ON u.SIRKETNO=o.SIRKETNO AND u.KAYNAKKOD=o.KAYNAKKOD
                WHERE o.SIRKETNO='17' AND o.EVRAKTIP=54
                      AND o.URETIMNO IN ({wph})
                      AND ISNULL(LTRIM(RTRIM(o.KAYNAKKOD)), '') <> ''
                      AND {wc_col} IN ({wc_ph})
                GROUP BY o.URETIMNO, LTRIM(RTRIM(o.KAYNAKKOD)), u.KAYNAKAD, u.LKOD1
                ORDER BY o.URETIMNO, LTRIM(RTRIM(o.KAYNAKKOD))
                """,
                tuple(chunk) + tuple(turning_codes),
            )
            for row in rows:
                uo = str(row[0]).strip()
                mcode = str(row[1]).strip()
                if not uo or not mcode:
                    continue
                total_qty = max(0.0, round(_f(row[4]), 4))
                rko_scrap = max(0.0, round(_f(row[5]), 4))
                rkh_scrap = rkh_scrap_by_wo_machine.get((uo, mcode), 0.0)
                scrap_qty = max(rko_scrap, rkh_scrap)
                good_qty = max(0.0, round(total_qty - scrap_qty, 4))
                outputs_by_wo[uo].append(
                    {
                        "machineCode": mcode,
                        "machineName": str(row[2] or "").strip(),
                        "erpCode": str(row[3] or "").strip(),
                        "producedQty": good_qty,
                        "totalProducedQty": total_qty,
                        "goodQty": good_qty,
                        "scrapQty": scrap_qty,
                        "runCount": int(row[6] or 0),
                        "lastRunAt": _combine_sql_dt(row[7], row[8]),
                    }
                )
    except Exception as exc:
        logger.debug("URTRKO per-machine turning aggregation skipped: %s", exc)
        return {}
    return outputs_by_wo


def _parse_iso_dt_for_compare(value: str | None) -> datetime | None:
    if not value:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        if len(text) >= 10:
            try:
                d_val = date.fromisoformat(text[:10])
                return datetime(d_val.year, d_val.month, d_val.day, tzinfo=ISTANBUL)
            except ValueError:
                return None
        return None
    if parsed.year < 2000:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=ISTANBUL)
    return parsed


def _max_iso_timestamp(*values: str | None) -> str | None:
    best_str: str | None = None
    best_dt: datetime | None = None
    for val in values:
        if not val:
            continue
        parsed = _parse_iso_dt_for_compare(val)
        if parsed is not None:
            if best_dt is None or parsed > best_dt:
                best_dt = parsed
                best_str = val
        elif best_str is None:
            best_str = val
    return best_str


def _query_urtrko_downstream_machine_outputs(
    conn,
    wo_ids: list[str],
    work_centers: tuple[str, ...] = PISTON_DOWNSTREAM_MACHINE_WORK_CENTERS,
) -> dict[tuple[str, str], list[dict[str, Any]]]:
    """Aggregate URTRKO + URTRKH downstream outputs per (URETIMNO, ISMERKEZKOD, KAYNAKKOD)."""
    if not wo_ids or not work_centers:
        return {}
    outputs_by_wo_wc: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    try:
        col_rows = _query(
            conn,
            """
            SELECT COLUMN_NAME
            FROM INFORMATION_SCHEMA.COLUMNS WITH (NOLOCK)
            WHERE TABLE_SCHEMA='dbo' AND TABLE_NAME='URTRKO'
            """,
        )
        cols = {str(r[0]).strip().upper() for r in col_rows if r and r[0]}
        qty_col = next((c for c in ("MIKTAR", "OPMIKTAR", "URETIMMIKTAR", "SAGLAMMIKTAR") if c in cols), None)
        scrap_col = next((c for c in ("FIREMIKTAR", "OPFIREMIKTAR", "HURDAMIKTAR") if c in cols), None)
        if not qty_col:
            return {}
        has_work_center = "ISMERKEZKOD" in cols
        qty_expr = f"SUM(ISNULL(o.{qty_col}, 0))"
        scrap_expr = f"SUM(ISNULL(o.{scrap_col}, 0))" if scrap_col else "0"
        wc_ph = ",".join(["%s"] * len(work_centers))
        wc_join = (
            ""
            if has_work_center
            else "JOIN dbo.URTROT r WITH (NOLOCK) ON r.SIRKETNO=o.SIRKETNO AND r.EVRAKTIP=o.EVRAKTIP AND r.EVRAKNO=o.EVRAKNO AND r.OPERASYONNO=o.OPERASYONNO"
        )
        wc_col = "o.ISMERKEZKOD" if has_work_center else "r.ISMERKEZKOD"
        allowed_wcs = set(work_centers)

        merged: dict[tuple[str, str, str], dict[str, Any]] = {}
        rkh_scrap_by_key: dict[tuple[str, str, str], float] = {}

        for start in range(0, len(wo_ids), 250):
            chunk = wo_ids[start : start + 250]
            wph = ",".join(["%s"] * len(chunk))
            try:
                rkh_rows = _query(
                    conn,
                    f"""
                    SELECT h.URETIMNO,
                           LTRIM(RTRIM(h.ISMERKEZKOD)) AS ISMERKEZKOD,
                           LTRIM(RTRIM(h.KAYNAKKOD)) AS KAYNAKKOD,
                           SUM(ISNULL(h.MIKTAR, 0)) AS SCRAP_QTY
                    FROM dbo.URTRKH h WITH (NOLOCK)
                    WHERE h.SIRKETNO='17' AND h.EVRAKTIP=54
                          AND h.URETIMNO IN ({wph})
                          AND ISNULL(LTRIM(RTRIM(h.KAYNAKKOD)), '') <> ''
                          AND LTRIM(RTRIM(h.ISMERKEZKOD)) IN ({wc_ph})
                    GROUP BY h.URETIMNO, LTRIM(RTRIM(h.ISMERKEZKOD)), LTRIM(RTRIM(h.KAYNAKKOD))
                    """,
                    tuple(chunk) + tuple(work_centers),
                )
                for rkh_uo, rkh_wc, rkh_mc, rkh_qty in rkh_rows:
                    key = (str(rkh_uo or "").strip(), str(rkh_wc or "").strip(), str(rkh_mc or "").strip()[:32])
                    if key[0] and key[1] in allowed_wcs and key[2]:
                        rkh_scrap_by_key[key] = round(
                            rkh_scrap_by_key.get(key, 0.0) + max(0.0, _f(rkh_qty)),
                            4,
                        )
            except Exception as rkh_exc:
                logger.debug("URTRKH per-machine downstream scrap aggregation skipped: %s", rkh_exc)

            rows = _query(
                conn,
                f"""
                SELECT o.URETIMNO,
                       LTRIM(RTRIM({wc_col})) AS ISMERKEZKOD,
                       LTRIM(RTRIM(o.KAYNAKKOD)) AS KAYNAKKOD,
                       ISNULL(u.KAYNAKAD, ''),
                       ISNULL(u.LKOD1, ''),
                       {qty_expr} AS PROD_QTY,
                       {scrap_expr} AS SCRAP_QTY,
                       COUNT(*) AS RUN_CNT,
                       MAX(o.BITTARIH) AS MAX_BITTARIH,
                       MAX(o.BITTARIHSAAT) AS MAX_BITTARIHSAAT
                FROM dbo.URTRKO o WITH (NOLOCK)
                {wc_join}
                LEFT JOIN dbo.URTKYN u WITH (NOLOCK) ON u.SIRKETNO=o.SIRKETNO AND u.KAYNAKKOD=o.KAYNAKKOD
                WHERE o.SIRKETNO='17' AND o.EVRAKTIP=54
                      AND o.URETIMNO IN ({wph})
                      AND ISNULL(LTRIM(RTRIM(o.KAYNAKKOD)), '') <> ''
                      AND LTRIM(RTRIM({wc_col})) IN ({wc_ph})
                GROUP BY o.URETIMNO, LTRIM(RTRIM({wc_col})), LTRIM(RTRIM(o.KAYNAKKOD)), u.KAYNAKAD, u.LKOD1
                ORDER BY o.URETIMNO, LTRIM(RTRIM({wc_col})), LTRIM(RTRIM(o.KAYNAKKOD))
                """,
                tuple(chunk) + tuple(work_centers),
            )
            for row in rows:
                if len(row) < 8:
                    continue
                uo = str(row[0] or "").strip()
                wc = str(row[1] or "").strip()
                mcode = str(row[2] or "").strip()[:32]
                if not uo or wc not in allowed_wcs or not mcode:
                    continue
                mname = str(row[3] or "").strip()[:120]
                erp_code = str(row[4] or "").strip()[:40]
                total_qty = max(0.0, round(_f(row[5]), 4))
                rko_scrap = max(0.0, round(_f(row[6]), 4))
                run_cnt = max(0, int(row[7] or 0))
                last_run = _normalize_iso_timestamp(
                    row[8] if len(row) > 8 else None,
                    row[9] if len(row) > 9 else None,
                )
                key = (uo, wc, mcode)
                acc = merged.get(key)
                if acc is None:
                    merged[key] = {
                        "machineCode": mcode,
                        "machineName": mname,
                        "erpCode": erp_code,
                        "totalQty": total_qty,
                        "rkoScrap": rko_scrap,
                        "runCount": run_cnt,
                        "lastRunAt": last_run,
                    }
                else:
                    if not acc["machineName"] and mname:
                        acc["machineName"] = mname
                    if not acc["erpCode"] and erp_code:
                        acc["erpCode"] = erp_code
                    acc["totalQty"] = round(acc["totalQty"] + total_qty, 4)
                    acc["rkoScrap"] = round(acc["rkoScrap"] + rko_scrap, 4)
                    acc["runCount"] += run_cnt
                    acc["lastRunAt"] = _max_iso_timestamp(acc["lastRunAt"], last_run)

        for (uo, wc, mcode), acc in sorted(merged.items()):
            rkh_scrap = rkh_scrap_by_key.get((uo, wc, mcode), 0.0)
            scrap_qty = round(max(acc["rkoScrap"], rkh_scrap), 4)
            total_qty = round(acc["totalQty"], 4)
            good_qty = max(0.0, round(total_qty - scrap_qty, 4))
            outputs_by_wo_wc[(uo, wc)].append(
                {
                    "machineCode": mcode,
                    "machineName": acc["machineName"],
                    "erpCode": acc["erpCode"],
                    "producedQty": good_qty,
                    "totalProducedQty": total_qty,
                    "goodQty": good_qty,
                    "scrapQty": scrap_qty,
                    "runCount": acc["runCount"],
                    "lastRunAt": acc["lastRunAt"],
                }
            )
    except Exception as exc:
        logger.debug("URTRKO per-machine downstream aggregation skipped: %s", exc)
        return {}
    return {k: v[:16] for k, v in outputs_by_wo_wc.items()}


def _reconcile_stage_with_machine_outputs(
    stage: dict[str, Any],
    machine_outputs: list[dict[str, Any]],
) -> None:
    """Attach per-machine outputs to a downstream stage and prevent multi-shift/multi-machine undercounting."""
    bounded = machine_outputs[:16]
    stage["machineOutputs"] = bounded
    if not bounded:
        return

    mo_total = round(sum(float(m.get("totalProducedQty") or 0.0) for m in bounded), 4)
    mo_scrap = round(sum(float(m.get("scrapQty") or 0.0) for m in bounded), 4)
    mo_good = round(sum(float(m.get("goodQty") or 0.0) for m in bounded), 4)
    cur_total = float(stage.get("totalProducedQty") or 0.0)
    cur_scrap = float(stage.get("scrapQty") or 0.0)
    cur_good = float(stage.get("goodQty") or 0.0)

    if mo_total > cur_total or mo_good > cur_good or mo_scrap > cur_scrap:
        reconciled_total = round(max(cur_total, mo_total), 4)
        reconciled_scrap = round(max(cur_scrap, mo_scrap), 4)
        reconciled_good = max(0.0, round(reconciled_total - reconciled_scrap, 4))
        stage["totalProducedQty"] = reconciled_total
        stage["scrapQty"] = reconciled_scrap
        stage["goodQty"] = reconciled_good
        stage["producedQty"] = reconciled_good

    best_run = _max_iso_timestamp(stage.get("lastRunAt"), *(m.get("lastRunAt") for m in bounded))
    if best_run:
        stage["lastRunAt"] = best_run
    if not stage.get("lastMachineCode"):
        latest_mo = max(
            bounded,
            key=lambda m: (
                _parse_iso_dt_for_compare(m.get("lastRunAt")) or datetime.min.replace(tzinfo=ISTANBUL),
                m.get("machineCode", ""),
            ),
        )
        if latest_mo.get("machineCode"):
            stage["lastMachineCode"] = latest_mo["machineCode"]
            stage["lastMachineName"] = latest_mo.get("machineName") or stage.get("lastMachineName")
            stage["lastErpCode"] = latest_mo.get("erpCode") or stage.get("lastErpCode")


def _trace_text(value: Any) -> str:
    return str(value).strip() if value is not None else ""


def _read_stock_evidence(conn, orders: list[dict[str, Any]], detail: set[str]) -> None:
    """SELSA company 17. One transfer order line, verified against its stock postings."""
    index = {o["uretimNo"]: o for o in orders}
    for order in orders:
        order.pop("warehouse145hDocuments", None)
        order.pop("otherStockMovements", None)
        order["warehouse145hStatus"] = "unavailable"
    if not index:
        return
    required = {
        "STKHAR": "SIRKETNO EVRAKTIP EVRAKNO SIRANO ID MALKOD SERINO EVRAKTARIH DEPOKOD DEPOKOD2 MIKTAR KULLANILANMIKTAR KAYITDURUM EVRAKDURUM GIRISCIKIS SONKAYNAKEVRAKNO SONKAYNAKSIRANO",
        "SERKRT": "SIRKETNO MALKOD SERINO MKOD4",
    }
    lines = {key: {} for key in index}
    movements = {key: {} for key in detail if key in index}
    review = set()
    identity_owner = {}
    try:
        for table, fields in required.items():
            actual = {str(x[0]).upper() for x in _query(conn, """
                SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA='dbo' AND TABLE_NAME=%s
            """, (table,))}
            missing = sorted(set(fields.split()) - actual)
            if missing:
                logger.warning("145H: %s eksik alanlar %s", table, ", ".join(missing))
                for order in orders:
                    order["warehouse145hStatus"] = "schema-mismatch"
                return
        keys = sorted(index)
        for start in range(0, len(keys), 200):
            chunk = keys[start:start + 200]
            marks = ",".join(["%s"] * len(chunk))
            # Serial cards can repeat. Never count one document twice.
            # Only the actual 145H order (type 3) supplies the receipt date and quantity.
            # Type 2 rows are supporting checks, not additional receipts.
            rows = _query(conn, f"""
                WITH cards AS (
                    SELECT DISTINCT SIRKETNO, MALKOD, SERINO, MKOD4
                    FROM dbo.SERKRT
                    WHERE SIRKETNO='17' AND MKOD4 IN ({marks}) AND SERINO<>''
                )
                SELECT s.MKOD4, h.MALKOD, h.EVRAKNO, h.SIRANO, h.ID, h.EVRAKTARIH,
                       h.MIKTAR, h.DEPOKOD, h.DEPOKOD2, h.KAYITDURUM, h.EVRAKDURUM,
                       h.KULLANILANMIKTAR, h.GIRISCIKIS,
                       CASE WHEN EXISTS (
                         SELECT 1 FROM dbo.SERKRT a
                         WHERE a.SIRKETNO=h.SIRKETNO AND a.MALKOD=h.MALKOD
                           AND a.SERINO=h.SERINO AND a.MKOD4<>s.MKOD4 AND a.MKOD4<>''
                       ) THEN 1 ELSE 0 END,
                       (SELECT COUNT(*) FROM dbo.STKHAR d
                        WHERE d.SIRKETNO=h.SIRKETNO AND d.MALKOD=h.MALKOD AND d.SERINO=h.SERINO
                          AND d.EVRAKTIP=2 AND d.KAYITDURUM=1 AND d.GIRISCIKIS=1
                          AND d.DEPOKOD=h.DEPOKOD AND d.DEPOKOD2=h.DEPOKOD2
                          AND d.SONKAYNAKEVRAKNO=h.EVRAKNO AND d.SONKAYNAKSIRANO=h.SIRANO
                          AND d.MIKTAR=h.MIKTAR
                          AND EXISTS (
                              SELECT 1 FROM dbo.STKHAR r
                              WHERE r.SIRKETNO=d.SIRKETNO AND r.EVRAKTIP=2 AND r.EVRAKNO=d.EVRAKNO
                                AND r.KAYITDURUM=1 AND r.GIRISCIKIS=0 AND r.MALKOD=d.MALKOD
                                AND r.SERINO=d.SERINO AND r.DEPOKOD=h.DEPOKOD2
                                AND r.DEPOKOD2=h.DEPOKOD AND r.MIKTAR=d.MIKTAR
                          ))
                FROM cards s JOIN dbo.STKHAR h
                  ON h.SIRKETNO=s.SIRKETNO AND h.MALKOD=s.MALKOD AND h.SERINO=s.SERINO
                WHERE h.SIRKETNO='17' AND h.EVRAKTIP=3
                  AND (h.DEPOKOD2='145H' OR h.DEPOKOD='145H')
            """, tuple(chunk))
            for trace, product, number, seq, rid, day, qty, src, dest, active, closed, used, direction, ambiguous, linked in rows:
                wo, code, number, seq, rid, src, dest = map(
                    _trace_text, (trace, product, number, seq, rid, src, dest))
                if wo not in chunk:
                    continue
                stamp = _normalize_iso_date(day)
                identity = json.dumps(["3", number, seq], separators=(",", ":"), ensure_ascii=False)
                if (code.upper() != index[wo]["product"].strip().upper() or
                        not all((stamp, number, seq, rid, src)) or len(identity) > 160 or len(src) > 40 or
                        dest != "145H" or src == "145H" or active != 1 or closed != 1 or direction != 1 or
                        ambiguous or linked != 1 or qty is None or qty != used or
                        not _f(qty).is_integer() or not (0 < qty <= 1_000_000_000)):
                    review.add(wo)
                    continue
                # "0" is the receiver's normalized non-cancelled value. There is
                # no IPTAL field. Require active, closed, fully used and posted.
                row = dict(lineId=identity, trace=wo, product=code, source=src, destination=dest,
                           documentAt=stamp, quantity=int(qty), cancellationCode="0")
                prior = identity_owner.setdefault(identity, (wo, rid, row))
                if prior != (wo, rid, row):
                    review.update((wo, prior[0]))
                lines[wo][identity] = row
        # Non-receipt stock movements for specifically reviewed traces only.
        # Restrict to production and scrap. A subsequent 145H -> 145 move
        # is not a cancellation of the original order.
        if movements:
            marks = ",".join(["%s"] * len(movements))
            extra = _query(conn, f"""
                SELECT DISTINCT s.MKOD4,h.MALKOD,h.ID,h.EVRAKTIP,h.EVRAKNO,h.SIRANO,
                       h.EVRAKTARIH,h.MIKTAR,h.DEPOKOD,h.DEPOKOD2,h.GIRISCIKIS
                FROM dbo.SERKRT s JOIN dbo.STKHAR h
                  ON h.SIRKETNO=s.SIRKETNO AND h.MALKOD=s.MALKOD AND h.SERINO=s.SERINO
                WHERE s.SIRKETNO='17' AND s.MKOD4 IN ({marks}) AND s.SERINO<>''
                  AND h.KAYITDURUM=1 AND (h.EVRAKTIP=51 OR
                     (h.EVRAKTIP=2 AND h.GIRISCIKIS=1 AND (h.DEPOKOD2='ISK' OR h.DEPOKOD='145H')))
            """, tuple(movements))
            for trace, product, rid, kind, number, seq, day, qty, src, dest, direction in extra:
                wo, code, src, dest = map(_trace_text, (trace, product, src, dest))
                stamp = _normalize_iso_date(day)
                if wo not in movements or code.upper() != index[wo]["product"].strip().upper():
                    continue
                identity = json.dumps([str(kind), str(number), str(seq), str(rid)], separators=(",", ":"))
                if (not stamp or not rid or len(identity) > 160 or max(len(src), len(dest)) > 40 or
                        direction not in (0, 1) or not qty or not _f(qty).is_integer() or abs(qty) > 1_000_000_000):
                    continue
                if direction == 0:
                    src, dest = dest, src
                if identity in identity_owner and identity_owner[identity][0] != wo:
                    review.update((wo, identity_owner[identity][0]))
                    continue
                identity_owner[identity] = (wo, str(rid), None)
                movements[wo][identity] = dict(lineId=identity, trace=wo, product=code, source=src,
                    destination=dest, documentAt=stamp, quantity=int(qty), cancellationCode=None)
        for wo, order in index.items():
            if wo in review or len(lines[wo]) > 64:
                order["warehouse145hStatus"] = "review"
                continue
            order["warehouse145hStatus"] = "read"
            order["warehouse145hDocuments"] = sorted(lines[wo].values(), key=lambda x: (x["documentAt"], x["lineId"]))
            if wo in movements and len(movements[wo]) <= 128:
                order["otherStockMovements"] = sorted(movements[wo].values(), key=lambda x: (x["documentAt"], x["lineId"]))
    except Exception as exc:
        logger.warning("145H STKHAR/SERKRT okuması başarısız (%s)", type(exc).__name__)


def _attach_package_sources(conn, orders: list[dict[str, Any]]) -> None:
    """Match the 145H serial to a single RZ output and trace same-product inputs once."""
    docs = {line["lineId"]: line for order in orders if order.get("warehouse145hStatus") == "read"
            for line in order.get("warehouse145hDocuments", [])}
    numbers = sorted({json.loads(key)[1] for key in docs})
    for offset in range(0, len(numbers), 150):
        chunk = numbers[offset:offset + 150]
        marks = ",".join(["%s"] * len(chunk))
        rows = _query(conn, f"""
            SELECT h.EVRAKNO, h.SIRANO, h.MALKOD, h.SERINO, h.MIKTAR,
                   p.EVRAKNO, p.ID, p.MIKTAR, d.ID, d.GIRISCIKIS, d.MIKTAR,
                   s.MKOD4, d.DEPOKOD, h.DEPOKOD, d.KAYITDURUM
            FROM dbo.STKHAR h
            JOIN dbo.STKHAR p ON p.SIRKETNO=h.SIRKETNO AND p.MALKOD=h.MALKOD
              AND p.SERINO=h.SERINO AND p.EVRAKTIP=51 AND p.EVRAKNO LIKE 'RZ%%'
              AND p.GIRISCIKIS=0 AND p.KAYITDURUM=1 AND p.EVRAKTARIH<=h.EVRAKTARIH
            JOIN dbo.STKHAR d ON d.SIRKETNO=p.SIRKETNO AND d.MALKOD=p.MALKOD
              AND d.EVRAKTIP=51 AND d.EVRAKNO=p.EVRAKNO
            LEFT JOIN dbo.SERKRT s ON s.SIRKETNO=d.SIRKETNO AND s.MALKOD=d.MALKOD AND s.SERINO=d.SERINO
            WHERE h.SIRKETNO='17' AND h.EVRAKTIP=3 AND h.DEPOKOD2='145H'
              AND h.KAYITDURUM=1 AND h.EVRAKDURUM=1 AND h.GIRISCIKIS=1 AND h.EVRAKNO IN ({marks})
        """, tuple(chunk))
        groups = defaultdict(list)
        for row in rows:
            key = json.dumps(["3", _trace_text(row[0]), _trace_text(row[1])], separators=(",", ":"))
            if key in docs:
                groups[key].append(row)
        for key, group in groups.items():
            line = docs[key]
            # A partial package, ambiguous serial or missing component cannot prove a share.
            line["packageReview"] = True
            unique = {}
            for _, _, product, serial, qty, number, output, packed, rid, direction, amount, trace, depot, source, active in group:
                trace = _trace_text(trace)
                if (not serial or not rid or not output or not number or active != 1 or
                        _trace_text(product) != line["product"] or _trace_text(depot) != line["source"] or
                        _trace_text(source) != line["source"] or qty != line["quantity"] or packed != qty or
                        not trace.startswith("230-" if line["trace"].startswith("230-") else "320-") or not amount or amount < 0 or not float(amount).is_integer() or
                        direction not in (0, 1) or (direction == 0 and (rid != output or trace != line["trace"]))):
                    break
                item = (_trace_text(number), direction, trace, int(amount))
                if unique.setdefault(rid, item) != item:
                    break
            else:
                outputs = [item for item in unique.values() if item[1] == 0]
                inputs = [item for item in unique.values() if item[1] == 1]
                own = sum(item[3] for item in inputs if item[2] == line["trace"])
                if (len(outputs) == 1 and len({item[0] for item in unique.values()}) == 1
                        and 0 < own <= line["quantity"] == sum(item[3] for item in inputs)):
                    del line["packageReview"]
                    line["packageNumber"] = outputs[0][0]
                    line["ownQuantity"] = own


def _read_operation_evidence(conn, orders: list[dict[str, Any]], detail: set[str]) -> None:
    """Collect a bounded set of original Torna and Delme runs and scrap rows."""
    if not detail:
        return
    keys = sorted(detail)
    marks = ",".join(["%s"] * len(keys))
    for table, field in (("URTRKO", "operationRuns"), ("URTRKH", "scrapEntries")):
        try:
            cols = {str(r[0]).strip().upper() for r in _query(conn, """
                SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA='dbo' AND TABLE_NAME=%s
            """, (table,))}
            options = ("MIKTAR",) if table == "URTRKH" else ("MIKTAR", "OPMIKTAR", "URETIMMIKTAR", "SAGLAMMIKTAR")
            amount = next((c for c in options if c in cols), None)
            if not amount:
                continue
            row_id = "o.ID" if "ID" in cols else "NULL"
            machine = "o.KAYNAKKOD" if "KAYNAKKOD" in cols else "NULL"
            fire = next(("o." + c for c in ("FIREMIKTAR", "OPFIREMIKTAR", "HURDAMIKTAR") if c in cols), "NULL")
            ended = "o.BITTARIH" if "BITTARIH" in cols else "NULL"
            rows = _query(conn, f"""
                SELECT o.URETIMNO, o.EVRAKNO, o.OPERASYONNO, {row_id}, {machine},
                       o.{amount}, {fire}, {ended}
                FROM dbo.{table} o
                WHERE o.SIRKETNO='17' AND o.EVRAKTIP=54 AND o.URETIMNO IN ({marks})
                ORDER BY o.URETIMNO, o.EVRAKNO, o.OPERASYONNO, {row_id if row_id != "NULL" else "o." + amount}
            """, tuple(keys))
            grouped = defaultdict(list)
            for wo, no, op, ident, resource, qty, scrap, day in rows:
                group = grouped[(_trace_text(wo), _trace_text(no), _trace_text(op))]
                if len(group) <= 128:
                    group.append(dict(rowId=_trace_text(ident), machineCode=_trace_text(resource),
                                      quantity=_f(qty) if qty is not None else None,
                                      scrapQty=_f(scrap) if scrap is not None else None,
                                      day=_normalize_iso_date(day)))
            for order in orders:
                if order["uretimNo"] not in detail:
                    continue
                for stage in order["stages"]:
                    if stage["workCenterCode"] not in ("010", "040"):
                        continue
                    group = grouped[(order["uretimNo"], stage["isemriNo"], stage["operationNo"])]
                    if len(group) <= 128:
                        stage[field] = group
        except Exception as exc:
            logger.warning("%s detay okuması başarısız (%s)", table, type(exc).__name__)


def _review_orders(orders: list[dict[str, Any]]) -> set[str]:
    """An optional, local IT list requests detail for up to 20 existing charges."""
    path = Path(__file__).with_name("cpm_review_orders.txt")
    try:
        if not path.is_file() or path.stat().st_size > 1024:
            return set()
        keys = {line.strip() for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()}
        if len(keys) > 20 or any(not re.fullmatch(r"320-[0-9]{1,32}", key) for key in keys):
            logger.warning("CPM detay listesi geçersiz.")
            return set()
        return keys.intersection(order["uretimNo"] for order in orders)
    except (OSError, UnicodeError):
        logger.warning("CPM detay listesi okunamadı.")
        return set()


def _query_warehouse_145_transfers(
    conn,
    wo_ids: list[str],
) -> dict[str, dict[str, Any]]:
    """Sum incoming dbo.STKHAR transfers into depot 145 / 145H matched by work order traceability."""
    if not wo_ids:
        return {}
    transfers_by_wo: dict[str, dict[str, Any]] = {}
    try:
        col_rows = _query(
            conn,
            """
            SELECT COLUMN_NAME
            FROM INFORMATION_SCHEMA.COLUMNS WITH (NOLOCK)
            WHERE TABLE_SCHEMA='dbo' AND TABLE_NAME='STKHAR'
            """,
        )
        cols = {str(r[0]).strip().upper() for r in col_rows if r and r[0]}
        if not cols:
            return {}

        wo_cols = [c for c in ("URETIMNO", "IZLENEBILIRLIKNO", "PARTINO", "SERINO") if c in cols]
        if not wo_cols:
            return {}
        if len(wo_cols) == 1:
            wo_expr = f"LTRIM(RTRIM(ISNULL(h.{wo_cols[0]}, '')))"
        else:
            wo_expr = (
                "COALESCE("
                + ", ".join(f"NULLIF(LTRIM(RTRIM(ISNULL(h.{c}, ''))), '')" for c in wo_cols)
                + ")"
            )

        has_depo = "DEPOKOD" in cols
        has_hedef = "HEDEFDEPOKOD" in cols
        if not has_depo and not has_hedef:
            return {}

        # A source depot alone does not prove receipt. Only a positive inbound
        # column can establish direction when no destination was recorded.
        source = "LTRIM(RTRIM(ISNULL(h.DEPOKOD, '')))" if has_depo else "''"
        dest = "LTRIM(RTRIM(ISNULL(h.HEDEFDEPOKOD, '')))" if has_hedef else "''"
        incoming = [c for c in ("STOKGIRIS", "GIRISMIKTAR") if c in cols]
        to_depot = incoming + [c for c in ("KULLANILANMIKTAR", "MIKTAR", "STOKCIKIS", "STOKMIKTAR") if c in cols]
        if not to_depot or (not has_hedef and not incoming):
            return {}

        def first_quantity(names: list[str]) -> str:
            if not names:
                return "0"
            return "COALESCE(" + ", ".join(f"NULLIF(h.{name}, 0)" for name in names) + ", 0)"

        qty_expr = (
            f"CASE WHEN {dest} LIKE '145%%' AND {source} NOT LIKE '145%%' THEN {first_quantity(to_depot)} "
            f"WHEN {dest} = '' AND {source} LIKE '145%%' THEN {first_quantity(incoming)} ELSE 0 END"
        )

        sirket_cond = "h.SIRKETNO='17' AND " if "SIRKETNO" in cols else ""
        date_col = next((c for c in ("EVRAKTARIH", "TARIH", "ISLEMTARIH", "KAYITTARIH") if c in cols), None)
        time_col = next((c for c in ("EVRAKSAAT", "SAAT", "ISLEMSAAT", "KAYITSAAT") if c in cols), None)
        # Keep the maximum time paired with its day. Combine days below.
        date_expr = f"h.{date_col}" if date_col else "NULL"
        group_by = f"{wo_expr}, {date_expr}" if date_col else wo_expr
        time_expr = f"MAX(h.{time_col})" if time_col else "NULL"

        for start in range(0, len(wo_ids), 250):
            chunk = wo_ids[start : start + 250]
            wph = ",".join(["%s"] * len(chunk))
            rows = _query(
                conn,
                f"""
                SELECT {wo_expr} AS WO_ID,
                       SUM({qty_expr}) AS TRANSFERRED_QTY,
                       {date_expr} AS LAST_TRANSFER_DATE,
                       {time_expr} AS LAST_TRANSFER_TIME
                FROM dbo.STKHAR h WITH (NOLOCK)
                WHERE {sirket_cond}({qty_expr}) > 0
                      AND {wo_expr} IN ({wph})
                GROUP BY {group_by}
                """,
                tuple(chunk),
            )
            for row in rows:
                if len(row) < 2:
                    continue
                uo = str(row[0] or "").strip()
                if not uo:
                    continue
                qty = max(0.0, round(_f(row[1]), 4))
                if qty <= 0.0:
                    continue
                last_at = _normalize_iso_timestamp(
                    row[2] if len(row) > 2 else None,
                    row[3] if len(row) > 3 else None,
                )
                existing = transfers_by_wo.get(uo)
                if existing:
                    existing["qty"] = round(existing["qty"] + qty, 4)
                    existing["lastTransferAt"] = _max_iso_timestamp(existing["lastTransferAt"], last_at)
                else:
                    transfers_by_wo[uo] = {"qty": qty, "lastTransferAt": last_at}
    except Exception as exc:
        logger.debug("STKHAR warehouse 145 transfer query skipped: %s", exc)
        return {}
    return transfers_by_wo


def _is_stale_unclosed_work_order(
    *,
    order_date: str,
    order_status: int,
    stages: list[dict[str, Any]],
    turning_last_run_at: str | None,
    cutoff_dt: datetime,
    cutoff_date: str,
) -> bool:
    """Filter out historical unclosed orders older than cutoff without recent stage activity.

    Fresh URETIMDURUM=0 ('Bekleyen İş Emirleri') created within the 45-day lookback window
    (EVRAKTARIH >= cutoff_date) are always retained.
    """
    normalized_order_date = _normalize_iso_date(order_date)
    if not normalized_order_date:
        return False
    if normalized_order_date >= cutoff_date:
        return False

    latest_activity: datetime | None = _parse_iso_dt_for_compare(turning_last_run_at)
    for stage in stages:
        stage_dt = _parse_iso_dt_for_compare(stage.get("lastRunAt"))
        if stage_dt is not None and (latest_activity is None or stage_dt > latest_activity):
            latest_activity = stage_dt
        for mo in stage.get("machineOutputs") or ():
            mo_dt = _parse_iso_dt_for_compare(mo.get("lastRunAt"))
            if mo_dt is not None and (latest_activity is None or mo_dt > latest_activity):
                latest_activity = mo_dt

    if latest_activity is not None and latest_activity >= cutoff_dt:
        return False
    return True


def _query_non_piston_machine_activities(
    conn,
    lathe_codes: list[str],
    started_at: datetime,
) -> list[dict[str, Any]]:
    """Query recent (last 7 days) non-320 URTRKO runs on Piston 010 turning lathes."""
    cleaned_codes = sorted({c.strip() for c in lathe_codes if c and c.strip()})
    if not cleaned_codes:
        return []
    cutoff = (started_at - timedelta(days=NON_PISTON_ACTIVITY_LOOKBACK_DAYS)).strftime("%Y-%m-%d")
    by_machine: dict[str, dict[str, Any]] = {}
    try:
        for start in range(0, len(cleaned_codes), 250):
            chunk = cleaned_codes[start : start + 250]
            lph = ",".join(["%s"] * len(chunk))
            rows = _query(
                conn,
                f"""
                WITH RankedNonPiston AS (
                    SELECT LTRIM(RTRIM(ISNULL(o.KAYNAKKOD, ''))) AS KAYNAKKOD,
                           ISNULL(u.KAYNAKAD, '') AS KAYNAKAD,
                           LTRIM(RTRIM(ISNULL(o.URETIMNO, ''))) AS URETIMNO,
                           LTRIM(RTRIM(ISNULL(k.MAMULKOD, ''))) AS MAMULKOD,
                           o.BITTARIH,
                           o.BITTARIHSAAT,
                           ROW_NUMBER() OVER (
                               PARTITION BY LTRIM(RTRIM(ISNULL(o.KAYNAKKOD, '')))
                               ORDER BY o.BITTARIH DESC, o.BITTARIHSAAT DESC, o.ID DESC
                           ) AS rn
                    FROM dbo.URTRKO o WITH (NOLOCK)
                    LEFT JOIN dbo.URTKYN u WITH (NOLOCK)
                      ON u.SIRKETNO=o.SIRKETNO AND u.KAYNAKKOD=o.KAYNAKKOD
                    LEFT JOIN dbo.URTKRT k WITH (NOLOCK)
                      ON k.SIRKETNO=o.SIRKETNO AND k.EVRAKTIP=o.EVRAKTIP AND k.EVRAKNO=o.EVRAKNO
                    WHERE o.SIRKETNO='17'
                          AND o.BITTARIH >= %s
                          AND LTRIM(RTRIM(ISNULL(o.KAYNAKKOD, ''))) IN ({lph})
                          AND LTRIM(RTRIM(ISNULL(o.URETIMNO, ''))) <> ''
                          AND LTRIM(RTRIM(ISNULL(o.URETIMNO, ''))) NOT LIKE '320-%%'
                )
                SELECT KAYNAKKOD, KAYNAKAD, URETIMNO, MAMULKOD, BITTARIH, BITTARIHSAAT
                FROM RankedNonPiston
                WHERE rn = 1
                ORDER BY BITTARIH DESC, BITTARIHSAAT DESC, KAYNAKKOD ASC
                """,
                (cutoff,) + tuple(chunk),
            )
            for row in rows:
                if len(row) < 3:
                    continue
                machine_code = str(row[0] or "").strip()[:32]
                machine_name = str(row[1] or "").strip()[:120]
                uretim_no = str(row[2] or "").strip()[:40]
                if not machine_code or not uretim_no:
                    continue
                if uretim_no.upper().startswith("320-"):
                    continue
                product = str(row[3] or "").strip()[:40] if len(row) > 3 and row[3] is not None else ""
                last_run_at = _normalize_iso_timestamp(
                    row[4] if len(row) > 4 else None,
                    row[5] if len(row) > 5 else None,
                )
                candidate = {
                    "machineCode": machine_code,
                    "machineName": machine_name,
                    "uretimNo": uretim_no,
                    "product": product,
                    "lastRunAt": last_run_at,
                }
                existing = by_machine.get(machine_code)
                if existing is None:
                    by_machine[machine_code] = candidate
                else:
                    existing_dt = _parse_iso_dt_for_compare(existing["lastRunAt"])
                    cand_dt = _parse_iso_dt_for_compare(last_run_at)
                    if cand_dt is not None and (existing_dt is None or cand_dt > existing_dt):
                        by_machine[machine_code] = candidate
    except Exception as exc:
        logger.debug("URTRKO non-piston machine activities query skipped: %s", exc)
        return []
    ordered = sorted(
        by_machine.values(),
        key=lambda item: (item["lastRunAt"] or "", item["machineCode"]),
        reverse=True,
    )
    return ordered[:MAX_NON_PISTON_ACTIVITIES]


def _normalize_iso_timestamp(date_val: Any, time_val: Any = None) -> str | None:
    if date_val is None and time_val is not None:
        return _normalize_iso_timestamp(time_val, None)
    if date_val is None:
        return None
    if isinstance(date_val, datetime):
        if date_val.year < 2000:
            return None
        dt = date_val
        if isinstance(time_val, datetime):
            dt = dt.replace(hour=time_val.hour, minute=time_val.minute, second=time_val.second)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=ISTANBUL)
        return dt.isoformat()
    if isinstance(date_val, date):
        if date_val.year < 2000:
            return None
        hour = time_val.hour if isinstance(time_val, datetime) else 0
        minute = time_val.minute if isinstance(time_val, datetime) else 0
        second = time_val.second if isinstance(time_val, datetime) else 0
        return datetime(
            date_val.year,
            date_val.month,
            date_val.day,
            hour,
            minute,
            second,
            tzinfo=ISTANBUL,
        ).isoformat()
    text = str(date_val).strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.year < 2000:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=ISTANBUL)
    return parsed.isoformat()


def _normalize_iso_date(val: Any) -> str | None:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.date().isoformat() if val.year >= 2000 else None
    if isinstance(val, date):
        return val.isoformat() if val.year >= 2000 else None
    text = str(val).strip()
    if len(text) < 10:
        return None
    try:
        parsed = date.fromisoformat(text[:10])
    except ValueError:
        return None
    return parsed.isoformat() if parsed.year >= 2000 else None


def _parse_active_flag(raw: Any) -> bool:
    if raw is None:
        return True
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, (int, float)):
        return int(raw) != 0
    text = str(raw).strip().lower()
    if text in {"0", "false", "no", "n", "pasif"}:
        return False
    return True


def _query_piston_route_steps(conn, products: list[str]) -> list[dict[str, Any]]:
    """Query dbo.MAMROT route steps for Piston operations (010, 040, 060, 160, 290)."""
    if not products:
        return []
    allowed_wcs = set(PISTON_ROUTE_WORK_CENTERS)
    wc_ph = ",".join(["%s"] * len(PISTON_ROUTE_WORK_CENTERS))
    seen: set[tuple[str, str, int, str]] = set()
    steps: list[dict[str, Any]] = []
    try:
        for start in range(0, len(products), 250):
            chunk = products[start : start + 250]
            prod_ph = ",".join(["%s"] * len(chunk))
            rows = _query(
                conn,
                f"""
                SELECT LTRIM(RTRIM(ISNULL(r.MAMULKOD, ''))),
                       LTRIM(RTRIM(ISNULL(r.VERSIYONNO, ''))),
                       ISNULL(r.OPERASYONNO, 10),
                       LTRIM(RTRIM(ISNULL(r.ISMERKEZKOD, ''))),
                       ISNULL(r.ACIKLAMA, ''),
                       ISNULL(r.KAYITDURUM, 1)
                FROM dbo.MAMROT r WITH (NOLOCK)
                WHERE r.SIRKETNO='17'
                      AND r.MAMULKOD IN ({prod_ph})
                      AND LTRIM(RTRIM(ISNULL(r.ISMERKEZKOD, ''))) IN ({wc_ph})
                ORDER BY r.MAMULKOD, r.VERSIYONNO, r.OPERASYONNO, r.ISMERKEZKOD
                """,
                tuple(chunk) + PISTON_ROUTE_WORK_CENTERS,
            )
            for row in rows:
                if len(row) < 5:
                    continue
                product = str(row[0] or "").strip()[:40]
                version = str(row[1] or "").strip()[:32]
                wc_code = str(row[3] or "").strip()[:24]
                if not product or wc_code not in allowed_wcs:
                    continue
                try:
                    op_no = max(0, min(9999, int(row[2] if row[2] is not None else 10)))
                except (TypeError, ValueError):
                    op_no = 10
                dedupe_key = (product, version, op_no, wc_code)
                if dedupe_key in seen:
                    continue
                seen.add(dedupe_key)
                steps.append(
                    {
                        "product": product,
                        "version": version,
                        "opNo": op_no,
                        "workCenterCode": wc_code,
                        "workCenterName": str(row[4] or "").strip()[:120],
                        "active": _parse_active_flag(row[5] if len(row) > 5 else 1),
                    }
                )
                if len(steps) >= MAX_ROUTE_STEPS:
                    return steps
    except Exception as exc:
        logger.debug("MAMROT route steps query skipped: %s", exc)
        return []
    return steps


_NON_PISTON_STOPPAGE_MACHINE_RE = re.compile(
    r"(?:^(?:Ç\.F|C\.F)|KANAL\s*FREZE|TAŞLAMA|TASLAMA|\bGTM\b)",
    re.IGNORECASE,
)


def _is_non_piston_stoppage(machine_name: str, uretim_no: str | None) -> bool:
    wo = (uretim_no or "").strip().upper()
    if wo and not wo.startswith("320-"):
        return True
    if _NON_PISTON_STOPPAGE_MACHINE_RE.search(machine_name.strip()):
        return True
    return False


def _query_piston_machine_stoppages(conn, started_at: datetime) -> list[dict[str, Any]]:
    """Query recent dbo.URTRKD machine stoppages for Piston (last 7 days, bounded to 500)."""
    cutoff = (started_at - timedelta(days=STOPPAGE_LOOKBACK_DAYS)).strftime("%Y-%m-%d")
    by_id: dict[str, dict[str, Any]] = {}
    try:
        rows = _query(
            conn,
            f"""
            SELECT TOP {MAX_MACHINE_STOPPAGES}
                   d.ID,
                   LTRIM(RTRIM(ISNULL(d.KAYNAKKOD, ''))) AS KAYNAKKOD,
                   ISNULL(u.KAYNAKAD, '') AS KAYNAKAD,
                   ISNULL(u.LKOD1, '') AS LKOD1,
                   LTRIM(RTRIM(ISNULL(d.DURUSKOD, ''))) AS DURUSKOD,
                   ISNULL(d.ACIKLAMA, '') AS ACIKLAMA,
                   d.BASTARIH,
                   d.BASTARIHSAAT,
                   d.BITTARIH,
                   d.BITTARIHSAAT,
                   ISNULL(d.SURE, 0) AS SURE,
                   d.VARDIYAKOD,
                   d.URETIMNO
            FROM dbo.URTRKD d WITH (NOLOCK)
            LEFT JOIN dbo.URTKYN u WITH (NOLOCK)
              ON u.SIRKETNO=d.SIRKETNO AND u.KAYNAKKOD=d.KAYNAKKOD
            WHERE d.SIRKETNO='17'
                  AND d.BASTARIH >= %s
                  AND ISNULL(LTRIM(RTRIM(d.KAYNAKKOD)), '') <> ''
                  AND (d.URETIMNO IS NULL OR LTRIM(RTRIM(d.URETIMNO)) = '' OR LTRIM(RTRIM(d.URETIMNO)) LIKE '320-%%')
            ORDER BY d.BASTARIH DESC, d.BASTARIHSAAT DESC, d.ID DESC
            """,
            (cutoff,),
        )
        for row in rows:
            if len(row) < 11:
                continue
            machine_code = str(row[1] or "").strip()[:32]
            machine_name = str(row[2] or "").strip()[:120]
            started_iso = _normalize_iso_timestamp(row[6], row[7])
            if not machine_code or not started_iso:
                continue
            ended_iso = _normalize_iso_timestamp(row[8], row[9])
            reason_code = str(row[4] or "").strip()[:32]
            raw_id = str(row[0] or "").strip()
            stoppage_id = (raw_id or f"urtrkd-{machine_code}-{started_iso}-{reason_code}")[:80]
            duration_min = max(0.0, round(_f(row[10]), 4))
            if duration_min <= 0.0 and ended_iso:
                try:
                    delta_s = (datetime.fromisoformat(ended_iso) - datetime.fromisoformat(started_iso)).total_seconds()
                    if delta_s > 0:
                        duration_min = round(delta_s / 60.0, 4)
                except ValueError:
                    pass
            shift_val = str(row[11]).strip()[:40] if len(row) > 11 and row[11] is not None and str(row[11]).strip() else None
            uretim_no = str(row[12]).strip()[:40] if len(row) > 12 and row[12] is not None and str(row[12]).strip() else None
            if _is_non_piston_stoppage(machine_name, uretim_no):
                continue
            by_id[stoppage_id] = {
                "id": stoppage_id,
                "machineCode": machine_code,
                "machineName": machine_name,
                "erpWorkCenterCode": str(row[3] or "").strip()[:40],
                "reasonCode": reason_code,
                "reasonName": str(row[5] or "").strip()[:160],
                "startedAt": started_iso,
                "endedAt": ended_iso,
                "durationMinutes": duration_min,
                "shift": shift_val,
                "uretimNo": uretim_no,
            }
    except Exception as exc:
        logger.debug("URTRKD machine stoppages query skipped: %s", exc)
        return []
    ordered = sorted(by_id.values(), key=lambda item: (item["startedAt"], item["id"]), reverse=True)
    return ordered[:MAX_MACHINE_STOPPAGES]


def _query_piston_shift_roster(conn, started_at: datetime) -> list[dict[str, Any]]:
    """Query dbo.PZTVRL weekly machine shift roster (shiftCount clamped 0..3)."""
    iso_cal = started_at.isocalendar()
    iso_year, iso_week = int(iso_cal.year), int(iso_cal.week)
    by_key: dict[tuple[str, str], dict[str, Any]] = {}
    try:
        rows = _query(
            conn,
            f"""
            SELECT TOP {MAX_SHIFT_ROSTER}
                   LTRIM(RTRIM(CAST(v.KAYNAKID AS NVARCHAR(32)))) AS KAYNAKKOD,
                   ISNULL(u.KAYNAKAD, '') AS KAYNAKAD,
                   v.YIL,
                   v.HAFTA,
                   COUNT(DISTINCT NULLIF(LTRIM(RTRIM(ISNULL(v.VARDIYAKOD, ''))), '')) AS SHIFT_CNT
            FROM dbo.PZTVRL v WITH (NOLOCK)
            LEFT JOIN dbo.URTKYN u WITH (NOLOCK)
              ON u.SIRKETNO=v.SIRKETNO AND u.KAYNAKKOD=LTRIM(RTRIM(CAST(v.KAYNAKID AS NVARCHAR(32))))
            WHERE v.SIRKETNO='17'
                  AND (v.YIL > %s OR (v.YIL = %s AND v.HAFTA >= %s))
            GROUP BY LTRIM(RTRIM(CAST(v.KAYNAKID AS NVARCHAR(32)))), ISNULL(u.KAYNAKAD, ''), v.YIL, v.HAFTA
            ORDER BY v.YIL ASC, v.HAFTA ASC, KAYNAKKOD ASC
            """,
            (iso_year, iso_year, iso_week),
        )
        for row in rows:
            if len(row) < 5:
                continue
            machine_code = str(row[0] or "").strip()[:32]
            if not machine_code:
                continue
            machine_name = str(row[1] or "").strip()[:120]
            try:
                year_val = int(row[2])
                week_val = int(row[3])
                week_start = date.fromisocalendar(year_val, week_val, 1).isoformat()
            except (TypeError, ValueError):
                continue
            try:
                raw_shifts = int(round(float(row[4] if row[4] is not None else 0)))
            except (TypeError, ValueError):
                raw_shifts = 0
            shift_count = max(0, min(3, raw_shifts))
            custom_note = str(row[5] or "").strip()[:200] if len(row) > 5 and row[5] is not None else ""
            note = custom_note or f"{year_val}-W{week_val:02d}"
            by_key[(machine_code, week_start)] = {
                "machineCode": machine_code,
                "machineName": machine_name,
                "weekStart": week_start,
                "shiftCount": shift_count,
                "note": note,
            }
    except Exception as exc:
        logger.debug("PZTVRL shift roster query skipped: %s", exc)
        return []
    ordered = sorted(by_key.values(), key=lambda item: (item["weekStart"], item["machineCode"]))
    return ordered[:MAX_SHIFT_ROSTER]


def _query_piston_call_off_releases(conn, products: list[str], started_at: datetime) -> list[dict[str, Any]]:
    """Query dbo.PZTSOH customer call-off releases for Piston products."""
    if not products:
        return []
    cutoff = (started_at - timedelta(days=CALLOFF_LOOKBACK_DAYS)).strftime("%Y-%m-%d")
    by_key: dict[tuple[str, str, str], dict[str, Any]] = {}
    try:
        for start in range(0, len(products), 250):
            chunk = products[start : start + 250]
            prod_ph = ",".join(["%s"] * len(chunk))
            rows = _query(
                conn,
                f"""
                SELECT TOP {MAX_CALLOFF_RELEASES}
                       LTRIM(RTRIM(ISNULL(p.RELEASENUMBER, ''))) AS RELEASENUMBER,
                       LTRIM(RTRIM(ISNULL(p.SIPARISNO, ''))) AS SIPARISNO,
                       LTRIM(RTRIM(ISNULL(p.MALKOD, ''))) AS MALKOD,
                       p.TESLIMTARIH,
                       SUM(ISNULL(p.MIKTAR, 0)) AS MIKTAR,
                       MAX(p.TALIMATTARIH) AS TALIMATTARIH
                FROM dbo.PZTSOH p WITH (NOLOCK)
                WHERE p.SIRKETNO='17'
                      AND p.MALKOD IN ({prod_ph})
                      AND p.TESLIMTARIH >= %s
                      AND ISNULL(p.MIKTAR, 0) > 0
                GROUP BY LTRIM(RTRIM(ISNULL(p.RELEASENUMBER, ''))),
                         LTRIM(RTRIM(ISNULL(p.SIPARISNO, ''))),
                         LTRIM(RTRIM(ISNULL(p.MALKOD, ''))),
                         p.TESLIMTARIH
                ORDER BY p.TESLIMTARIH ASC, MALKOD ASC
                """,
                tuple(chunk) + (cutoff,),
            )
            for row in rows:
                if len(row) < 5:
                    continue
                release_no = str(row[0] or "").strip()
                siparis_no = str(row[1] or "").strip()
                product = str(row[2] or "").strip()[:40]
                due_date = _normalize_iso_date(row[3])
                qty = max(0.0, round(_f(row[4]), 4))
                if not product or not due_date or qty <= 0.0:
                    continue
                if siparis_no and release_no and siparis_no != release_no:
                    doc_no = f"{siparis_no}-{release_no}"[:64]
                else:
                    doc_no = (release_no or siparis_no or f"PZTSOH-{product}-{due_date}")[:64]
                customer_name = str(row[6] or "").strip()[:160] if len(row) > 6 and row[6] is not None else ""
                status = (str(row[7] or "").strip()[:32] if len(row) > 7 and row[7] is not None else "") or "released"
                key = (doc_no, product, due_date)
                existing = by_key.get(key)
                if existing:
                    existing["quantity"] = round(existing["quantity"] + qty, 4)
                    if not existing["customerName"] and customer_name:
                        existing["customerName"] = customer_name
                else:
                    by_key[key] = {
                        "documentNo": doc_no,
                        "product": product,
                        "customerName": customer_name,
                        "dueDate": due_date,
                        "quantity": qty,
                        "status": status,
                    }
    except Exception as exc:
        logger.debug("PZTSOH call-off releases query skipped: %s", exc)
        return []
    ordered = sorted(by_key.values(), key=lambda item: (item["dueDate"], item["product"], item["documentNo"]))
    return ordered[:MAX_CALLOFF_RELEASES]


def _material_balances(conn, recipe_codes: set[str], *, is_filter: bool) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return kg inputs separately from native-unit, read-only Piston inventory."""
    rm_codes_set = recipe_codes.copy()
    raw_materials: list[dict[str, Any]] = []
    warehouse: dict[str, dict[str, Any]] = {}
    if not is_filter:
        # Only a verified KG card may introduce a zero when no balance exists.
        placeholders = ",".join(["%s"] * len(PISTON_CATALOG_CODES))
        catalog = _query(conn, f"""
            SELECT MALKOD FROM dbo.STKKRT WITH (NOLOCK)
            WHERE SIRKETNO='17' AND KAYITDURUM=1 AND BIRIM='KG'
              AND MALKOD IN ({placeholders})
            """, PISTON_CATALOG_CODES)
        rm_codes_set.update(str(row[0]).strip() for row in catalog)
    rm_codes = sorted(rm_codes_set)
    if rm_codes or not is_filter:
        # Read both views from the same grouped balances. Keep 250 and 960
        # for the material detail only. No recipe is required for inventory.
        conditions = []
        if rm_codes:
            rm_ph = ",".join(["%s"] * len(rm_codes))
            conditions.append(f"v.MALKOD IN ({rm_ph})")
        if not is_filter:
            conditions.append("v.DEPOKOD IN ('141', '320')")
        unit_default = "KG" if is_filter else ""
        rm_rows = _query(
            conn,
            f"""
            SELECT v.MALKOD, ISNULL(s.MALAD, ''), ISNULL(s.BIRIM, '{unit_default}'), v.DEPOKOD, ISNULL(d.DEPOAD, ''),
                   SUM(v.STOKGIRIS - v.STOKCIKIS) AS STOKMIKTAR
            FROM dbo.VW_STKDRM v WITH (NOEXPAND, NOLOCK)
            LEFT JOIN dbo.STKKRT s WITH (NOLOCK) ON s.SIRKETNO=v.SIRKETNO AND s.MALKOD=v.MALKOD
            LEFT JOIN dbo.DEPKRT d WITH (NOLOCK) ON d.SIRKETNO=v.SIRKETNO AND d.DEPOKOD=v.DEPOKOD
            WHERE v.SIRKETNO='17' AND ({' OR '.join(conditions)})
            GROUP BY v.MALKOD, s.MALAD, s.BIRIM, v.DEPOKOD, d.DEPOAD
            HAVING SUM(v.STOKGIRIS - v.STOKCIKIS) <> 0
            ORDER BY v.MALKOD, v.DEPOKOD
            """,
            tuple(rm_codes) or None,
        )
        rm_acc: dict[str, dict[str, Any]] = {}
        for code in rm_codes:
            rm_acc[code] = {
                "materialCode": code,
                "materialName": "",
                "unit": "KG",
                "depot141Kg": 0.0,
                "depot320Kg": 0.0,
                "depot230Kg": 0.0,
                "depot250Kg": 0.0,
                "depot960Kg": 0.0,
                "otherDepots": [],
            }
        for code, name, unit, depo, depoad, qty in rm_rows:
            code_s = str(code).strip()
            depo_s = str(depo).strip()
            if depo_s in EXCLUDED_SCRAP_DEPOTS:
                continue
            if not is_filter and depo_s in {"141", "320"}:
                item = warehouse.setdefault(code_s, {
                    "materialCode": code_s, "materialName": str(name).strip(),
                    "unit": str(unit).strip(), "depot141": 0.0, "depot320": 0.0,
                })
                item[f"depot{depo_s}"] = _f(qty)
            if code_s not in rm_acc:
                continue
            if not is_filter and str(unit).strip().upper() != "KG":
                del rm_acc[code_s]
                continue
            q_val = round(_f(qty), 4)
            rec = rm_acc[code_s]
            if not rec["materialName"]:
                rec["materialName"] = str(name).strip()
            rec["unit"] = str(unit).strip() or "KG"
            if depo_s == "141":
                rec["depot141Kg"] = round(rec["depot141Kg"] + q_val, 4)
            elif depo_s == "320" and not is_filter:
                rec["depot320Kg"] = round(rec["depot320Kg"] + q_val, 4)
            elif depo_s == "230" and is_filter:
                rec["depot230Kg"] = round(rec["depot230Kg"] + q_val, 4)
            elif depo_s == "250":
                rec["depot250Kg"] = round(rec["depot250Kg"] + q_val, 4)
            elif depo_s == "960":
                rec["depot960Kg"] = round(rec["depot960Kg"] + q_val, 4)
            else:
                rec["otherDepots"].append({"depotCode": depo_s, "depotName": str(depoad).strip(), "kg": q_val})
        for rec in rm_acc.values():
            area_depot_kg = rec["depot230Kg"] if is_filter else rec["depot320Kg"]
            rec["totalAvailableKg"] = round(rec["depot141Kg"] + area_depot_kg, 4)
            raw_materials.append(rec)
    return raw_materials, list(warehouse.values())


def _collect_area_snapshot(
    conn,
    *,
    area: str,
    collector_id: str,
    trigger_kind: str,
    request_id: str | None = None,
) -> dict[str, Any]:
    is_filter = area == "cubuk-filtre"
    read_shipments = collector_id == "selsa-lan-collector"
    capture = not is_filter and read_shipments
    skod9 = "230" if is_filter else "320"
    wo_prefix = "230-" if is_filter else "320-"
    raw_scope = "141+230" if is_filter else "141+320"
    area_label = "Çubuk Filtre" if is_filter else "Piston"
    started_at = datetime.now(ISTANBUL)
    cutoff_dt = (started_at - timedelta(days=WORK_ORDER_LOOKBACK_DAYS)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    cutoff_date = cutoff_dt.strftime("%Y-%m-%d")

    # 1. Discover all area products (SKOD9='320'|'230' OR active/recent 320-|230- work orders)
    prod_rows = _query(
        conn,
        f"""
        SELECT DISTINCT MALKOD FROM (
            SELECT MALKOD FROM dbo.STKKRT WITH (NOLOCK)
            WHERE SIRKETNO='17' AND KAYITDURUM=1 AND MALTIP=0 AND SKOD9='{skod9}'
            UNION
            SELECT MAMULKOD AS MALKOD FROM dbo.URTKRT WITH (NOLOCK)
            WHERE SIRKETNO='17' AND EVRAKTIP=54 AND URETIMNO LIKE '{wo_prefix}%' AND EVRAKTARIH >= '2025-01-01'
        ) P
        WHERE ISNULL(MALKOD, '') <> ''
        ORDER BY MALKOD
        """,
    )
    products = [str(r[0]).strip() for r in prod_rows]
    if not products:
        raise RuntimeError(f"CPM'de {area_label} ürünü bulunamadı.")
    prod_ph = ",".join(["%s"] * len(products))

    # 2. BOM raw material weights (MAMKRT)
    bom_rows = _query(
        conn,
        f"""
        SELECT k.MAMULKOD, k.VERSIYONNO, k.HAMMADDEKOD, ISNULL(s.MALAD, ''), k.MIKTAR, ISNULL(k.HAMMADDEBIRIM, 'GRAM')
        FROM dbo.MAMKRT k WITH (NOLOCK)
        LEFT JOIN dbo.STKKRT s WITH (NOLOCK) ON s.SIRKETNO=k.SIRKETNO AND s.MALKOD=k.HAMMADDEKOD
        WHERE k.SIRKETNO='17' AND k.KAYITDURUM=1
              AND k.MAMULKOD IN ({prod_ph})
              AND k.HAMMADDEKOD <> k.MAMULKOD
        ORDER BY k.MAMULKOD, k.VERSIYONNO
        """,
        tuple(products),
    )
    bom_by_prod: dict[str, dict[str, Any]] = {}
    rm_codes_set: set[str] = set()
    for malkod, _ver, hm, hmad, mik, brm in bom_rows:
        prod = str(malkod).strip()
        hm_code = str(hm).strip()
        if not hm_code:
            continue
        unit = str(brm).strip().upper() or "GRAM"
        raw_qty = _f(mik)
        grams = round(raw_qty * 1000.0, 4) if unit == "KG" else round(raw_qty, 4)
        if prod not in bom_by_prod or hm_code.startswith("Z"):
            bom_by_prod[prod] = {
                "product": prod,
                "materialCode": hm_code,
                "materialName": str(hmad).strip(),
                "grams": grams,
                "unit": "GRAM",
            }
        if hm_code.startswith("Z"):
            rm_codes_set.add(hm_code)
    bom_weights = [bom_by_prod[p] for p in sorted(bom_by_prod)]

    # 3. Raw Material Stocks (VW_STKDRM WITH NOEXPAND) -> 141 + (320|230) primary scope
    raw_materials, warehouse = _material_balances(conn, rm_codes_set, is_filter=is_filter)

    # 4. Product WIP & Finished Stocks (VW_STKDRM WITH NOEXPAND)
    stk_rows = _query(
        conn,
        f"""
        SELECT v.MALKOD, v.DEPOKOD, ISNULL(d.DEPOAD, ''), ISNULL(v.VERSIYONNO, ''),
               SUM(v.STOKGIRIS - v.STOKCIKIS) AS STOKMIKTAR
        FROM dbo.VW_STKDRM v WITH (NOEXPAND, NOLOCK)
        LEFT JOIN dbo.DEPKRT d WITH (NOLOCK) ON d.SIRKETNO=v.SIRKETNO AND d.DEPOKOD=v.DEPOKOD
        WHERE v.SIRKETNO='17' AND v.MALKOD IN ({prod_ph})
        GROUP BY v.MALKOD, v.DEPOKOD, d.DEPOAD, v.VERSIYONNO
        HAVING SUM(v.STOKGIRIS - v.STOKCIKIS) <> 0
        ORDER BY v.MALKOD, v.DEPOKOD, v.VERSIYONNO
        """,
        tuple(products),
    )
    stk_acc: dict[str, dict[str, Any]] = {}
    for prod in products:
        stk_acc[prod] = {
            "product": prod,
            "drillingQueueQty": 0.0,
            "deburringQueueQty": 0.0,
            "gkmQueueQty": 0.0,
            "gkmCompletedQty": 0.0,
            "formFrontQueueQty": 0.0,
            "millFrontQueueQty": 0.0,
            "filterVisualFrontQty": 0.0,
            "fasonHeatTreatmentQty": 0.0,
            "filterCompletedQty": 0.0,
            "finishedWarehouseQty": 0.0,
            "consignmentQty": 0.0,
            "scrapExcludedQty": 0.0,
            "depots": [],
        }
    for malkod, depo, depoad, ver, qty in stk_rows:
        prod = str(malkod).strip()
        depo_s = str(depo).strip()
        ver_s = str(ver).strip()
        q_val = round(_f(qty), 4)
        rec = stk_acc[prod]
        if depo_s in EXCLUDED_SCRAP_DEPOTS:
            if q_val > 0:
                rec["scrapExcludedQty"] = round(rec["scrapExcludedQty"] + q_val, 4)
            continue
        if q_val <= 0:
            continue
        rec["depots"].append({"depotCode": depo_s, "depotName": str(depoad).strip(), "version": ver_s, "qty": q_val})
        _classify_product_stock_depot(rec, depo_s, ver_s, q_val, is_filter)

    product_stocks = [
        stk_acc[p]
        for p in products
        if stk_acc[p]["depots"] or stk_acc[p]["scrapExcludedQty"] > 0
    ]

    # 5. Active & recent Work Orders (URTKRT + URTROT + latest URTRKO per stage)
    wo_header_rows = _query(
        conn,
        f"""
        SELECT TOP {MAX_WORK_ORDERS} URETIMNO, MAX(MAMULKOD) AS MAMULKOD,
               MAX(MIKTAR) AS MIKTAR, MAX(EVRAKTARIH) AS EVRAKTARIH, MIN(URETIMDURUM) AS MIN_DURUM
        FROM dbo.URTKRT WITH (NOLOCK)
        WHERE SIRKETNO='17' AND EVRAKTIP=54 AND URETIMNO LIKE '{wo_prefix}%%'
              AND (URETIMDURUM IN (0, 1, 2) OR EVRAKTARIH >= %s)
        GROUP BY URETIMNO
        ORDER BY MAX(EVRAKTARIH) DESC, URETIMNO DESC
        """,
        (cutoff_date,),
    )
    wo_ids = [str(r[0]).strip() for r in wo_header_rows if str(r[0]).strip()]
    wo_meta = {
        str(r[0]).strip(): {
            "uretimNo": str(r[0]).strip(),
            "product": str(r[1]).strip(),
            "targetQty": round(_f(r[2]), 4),
            "orderDate": str(r[3])[:10] if r[3] else "",
            "orderStatus": int(r[4] or 0),
        }
        for r in wo_header_rows
        if str(r[0]).strip()
    }

    stages_by_wo: dict[str, list[dict[str, Any]]] = defaultdict(list)
    if wo_ids:
        # Query in bounded chunks to stay well under SQL Server parameter limits
        for start in range(0, len(wo_ids), 250):
            chunk = wo_ids[start : start + 250]
            wph = ",".join(["%s"] * len(chunk))
            stage_rows = _query(
                conn,
                f"""
                WITH LatestRuns AS (
                    SELECT EVRAKNO, OPERASYONNO, KAYNAKKOD, BITTARIH, BITTARIHSAAT, VARDIYAKOD,
                           ROW_NUMBER() OVER (
                               PARTITION BY EVRAKNO, OPERASYONNO
                               ORDER BY BITTARIH DESC, BITTARIHSAAT DESC, ID DESC
                           ) AS rn
                    FROM dbo.URTRKO WITH (NOLOCK)
                    WHERE SIRKETNO='17' AND EVRAKTIP=54 AND URETIMNO IN ({wph})
                ),
                StageScrap AS (
                    SELECT EVRAKNO, OPERASYONNO, SUM(MIKTAR) AS SCRAP_QTY
                    FROM dbo.URTRKH
                    WHERE SIRKETNO='17' AND EVRAKTIP=54 AND URETIMNO IN ({wph})
                    GROUP BY EVRAKNO, OPERASYONNO
                )
                SELECT k.URETIMNO, k.EVRAKNO, ISNULL(k.VERSIYONNO, ''), k.MIKTAR,
                       r.OPERASYONNO, ISNULL(r.ISMERKEZKOD, ''), ISNULL(r.ACIKLAMA, ''),
                       r.OPMIKTAR, r.OPFIREMIKTAR, ISNULL(r.OPDURUM, 0),
                       lr.KAYNAKKOD, ISNULL(u.KAYNAKAD, ''), ISNULL(u.LKOD1, ''),
                       lr.BITTARIH, lr.BITTARIHSAAT, lr.VARDIYAKOD,
                       ss.SCRAP_QTY AS RKH_SCRAP_QTY
                FROM dbo.URTKRT k WITH (NOLOCK)
                JOIN dbo.URTROT r WITH (NOLOCK)
                  ON r.SIRKETNO=k.SIRKETNO AND r.EVRAKTIP=k.EVRAKTIP AND r.EVRAKNO=k.EVRAKNO
                LEFT JOIN LatestRuns lr
                  ON lr.EVRAKNO=k.EVRAKNO AND lr.OPERASYONNO=r.OPERASYONNO AND lr.rn=1
                LEFT JOIN StageScrap ss
                  ON ss.EVRAKNO=k.EVRAKNO AND ss.OPERASYONNO=r.OPERASYONNO
                LEFT JOIN dbo.URTKYN u WITH (NOLOCK)
                  ON u.SIRKETNO=k.SIRKETNO AND u.KAYNAKKOD=lr.KAYNAKKOD
                WHERE k.SIRKETNO='17' AND k.EVRAKTIP=54 AND k.URETIMNO IN ({wph})
                """,
                tuple(chunk) + tuple(chunk) + tuple(chunk),
            )
            for row in stage_rows:
                uo = str(row[0]).strip()
                wc = str(row[5]).strip()
                if not wc:
                    continue
                # Combine BITTARIH date + BITTARIHSAAT time if both present
                run_dt = None
                if isinstance(row[13], datetime) and row[13].year >= 2000:
                    if isinstance(row[14], datetime):
                        run_dt = row[13].replace(hour=row[14].hour, minute=row[14].minute, second=row[14].second)
                    else:
                        run_dt = row[13]
                total_produced = max(0.0, round(_f(row[7]), 4))
                op_fire = max(0.0, round(_f(row[8]), 4))
                rkh_scrap = max(0.0, round(_f(row[16]), 4)) if len(row) > 16 else 0.0
                scrap_qty = max(op_fire, rkh_scrap)
                good_qty = max(0.0, round(total_produced - scrap_qty, 4))
                stages_by_wo[uo].append(
                    {
                        "isemriNo": str(row[1]).strip(),
                        **({
                            "operationNo": _trace_text(row[4]),
                            "operationTotalQty": _f(row[7]) if row[7] is not None else None,
                            "operationScrapQty": _f(row[8]) if row[8] is not None else None,
                            "detailScrapQty": _f(row[16]) if len(row) > 16 and row[16] is not None else None,
                        } if capture else {}),
                        "version": str(row[2]).strip(),
                        "workCenterCode": wc,
                        "workCenterName": str(row[6]).strip(),
                        "targetQty": max(0.0, round(_f(row[3]), 4)),
                        "producedQty": good_qty,
                        "totalProducedQty": total_produced,
                        "goodQty": good_qty,
                        "scrapQty": scrap_qty,
                        "opStatus": int(row[9] or 0),
                        "lastMachineCode": str(row[10]).strip() if row[10] else None,
                        "lastMachineName": str(row[11]).strip() if row[11] else None,
                        "lastErpCode": str(row[12]).strip() if row[12] else None,
                        "lastRunAt": _fmt_iso_local(run_dt),
                        "lastShift": str(row[15]).strip() if row[15] else None,
                        "machineOutputs": [],
                    }
                )

    turning_codes = _FILTER_TURNING_CODES if is_filter else ("010",)
    machine_outputs_by_wo = _query_urtrko_turning_machine_outputs(conn, wo_ids, turning_codes)
    downstream_outputs_by_wo_wc = (
        _query_urtrko_downstream_machine_outputs(conn, wo_ids, PISTON_DOWNSTREAM_MACHINE_WORK_CENTERS)
        if not is_filter
        else {}
    )
    # Never feed unverified lines to the legacy automatic delivery path.
    warehouse_transfers_by_wo = {} if read_shipments else _query_warehouse_145_transfers(conn, wo_ids)

    stage_order = FILTER_STAGE_ORDER if is_filter else STAGE_ORDER
    work_orders: list[dict[str, Any]] = []
    for uo in wo_ids:
        meta = wo_meta[uo]
        stages = sorted(
            stages_by_wo.get(uo, []),
            key=lambda s: (stage_order.get(s["workCenterCode"], 99), s["isemriNo"]),
        )
        if not stages:
            continue
        if not is_filter and downstream_outputs_by_wo_wc:
            reconciled_wcs: set[str] = set()
            for stage in stages:
                wc = stage["workCenterCode"]
                if wc in PISTON_DOWNSTREAM_MACHINE_WORK_CENTERS and wc not in reconciled_wcs:
                    stage_machine_outputs = downstream_outputs_by_wo_wc.get((uo, wc), [])
                    if stage_machine_outputs:
                        _reconcile_stage_with_machine_outputs(stage, stage_machine_outputs)
                        reconciled_wcs.add(wc)
        if is_filter:
            current_stage = _derive_filter_wo_stage(stages)
            turning_stages = [s for s in stages if s["workCenterCode"] in _FILTER_TURNING_CODES]
            turning = next(
                (s for s in turning_stages if _stage_total_qty(s) > 0 or s["lastRunAt"]),
                None,
            ) or (turning_stages[0] if turning_stages else None)
            fason_dispatched_qty, fason_returned_qty = _derive_filter_fason_qtys(stages, current_stage)
        else:
            current_stage = _derive_wo_stage(stages)
            turning_stages = [s for s in stages if s["workCenterCode"] == "010"]
            turning = turning_stages[0] if turning_stages else None
            fason_dispatched_qty, fason_returned_qty = 0.0, 0.0
        turning_last_run_at = _max_iso_timestamp(
            turning["lastRunAt"] if turning else None,
            *(mo.get("lastRunAt") for mo in machine_outputs_by_wo.get(uo, [])),
        )
        if _is_stale_unclosed_work_order(
            order_date=meta["orderDate"],
            order_status=meta["orderStatus"],
            stages=stages,
            turning_last_run_at=turning_last_run_at,
            cutoff_dt=cutoff_dt,
            cutoff_date=cutoff_date,
        ):
            continue
        turning_total_qty = round(sum(_stage_total_qty(s) for s in turning_stages), 4) if turning_stages else 0.0
        turning_scrap_qty = round(sum(float(s.get("scrapQty", 0.0)) for s in turning_stages), 4) if turning_stages else 0.0
        turning_good_qty = round(sum(_stage_good_qty(s) for s in turning_stages), 4) if turning_stages else 0.0
        wh_transfer = warehouse_transfers_by_wo.get(uo)
        work_orders.append(
            {
                **meta,
                "currentStage": current_stage,
                "turningMachineCode": turning["lastMachineCode"] if turning else None,
                "turningMachineName": turning["lastMachineName"] if turning else None,
                "turningErpCode": turning["lastErpCode"] if turning else None,
                "turningProducedQty": turning_good_qty,
                "turningTotalProducedQty": turning_total_qty,
                "turningGoodQty": turning_good_qty,
                "turningScrapQty": turning_scrap_qty,
                "turningLastRunAt": turning_last_run_at,
                "fasonDispatchedQty": fason_dispatched_qty,
                "fasonReturnedQty": fason_returned_qty,
                "warehouseTransferredQty": wh_transfer["qty"] if wh_transfer else 0.0,
                "warehouseLastTransferAt": wh_transfer["lastTransferAt"] if wh_transfer else None,
                "turningMachineOutputs": machine_outputs_by_wo.get(uo, []),
                "stages": stages,
            }
        )

    if read_shipments:
        detail = _review_orders(work_orders) if capture else set()
        _read_stock_evidence(conn, work_orders, detail)
        try:
            _attach_package_sources(conn, work_orders)
        except Exception as exc:
            logger.warning("RZ kaynak eşlemesi okunamadı (%s)", type(exc).__name__)
            for order in work_orders:
                for line in order.get("warehouse145hDocuments", []):
                    line.pop("packageNumber", None)
                    line.pop("ownQuantity", None)
                    line["packageReview"] = True
        if capture:
            _read_operation_evidence(conn, work_orders, detail)

    # 6. Cycle times (MAMKYN.NKOD1) & resources (URTKYN)
    cycle_rows = _query(
        conn,
        f"""
        SELECT k.MAMULKOD, ISNULL(k.VERSIYONNO, ''), k.ISMERKEZKOD, k.KAYNAKKOD,
               ISNULL(u.KAYNAKAD, ''), ISNULL(u.LKOD1, ''), MAX(ISNULL(k.NKOD1, 0)) AS SURE
        FROM dbo.MAMKYN k WITH (NOLOCK)
        LEFT JOIN dbo.URTKYN u WITH (NOLOCK) ON u.SIRKETNO=k.SIRKETNO AND u.KAYNAKKOD=k.KAYNAKKOD
        WHERE k.SIRKETNO='17' AND k.KAYITDURUM=1 AND k.MAMULKOD IN ({prod_ph}) AND ISNULL(k.NKOD1, 0) > 0
        GROUP BY k.MAMULKOD, k.VERSIYONNO, k.ISMERKEZKOD, k.KAYNAKKOD, u.KAYNAKAD, u.LKOD1
        ORDER BY k.MAMULKOD, k.ISMERKEZKOD, k.KAYNAKKOD
        """,
        tuple(products),
    )
    cycle_times = []
    res_map: dict[str, dict[str, Any]] = {}
    for prod, ver, wc, rk, rname, lkod1, sure in cycle_rows:
        rk_s = str(rk).strip()
        erp_s = str(lkod1).strip()
        rname_s = str(rname).strip()
        cycle_times.append(
            {
                "product": str(prod).strip(),
                "version": str(ver).strip(),
                "workCenterCode": str(wc).strip(),
                "resourceCode": rk_s,
                "resourceName": rname_s,
                "erpWorkCenterCode": erp_s,
                "cycleSeconds": round(_f(sure), 4),
            }
        )
        if rk_s not in res_map:
            res_map[rk_s] = {
                "resourceCode": rk_s,
                "resourceName": rname_s,
                "erpWorkCenterCode": erp_s,
                "active": True,
            }

    # 7. Piston shop-floor & parameter extensions (MAMROT, URTRKD, PZTVRL, PZTSOH, non-Piston lathe activity)
    if not is_filter:
        route_steps = _query_piston_route_steps(conn, products)
        machine_stoppages = _query_piston_machine_stoppages(conn, started_at)
        shift_roster = _query_piston_shift_roster(conn, started_at)
        call_off_releases = _query_piston_call_off_releases(conn, products, started_at)
        piston_lathe_codes = sorted(
            {
                ct["resourceCode"]
                for ct in cycle_times
                if ct.get("workCenterCode") == "010" and ct.get("resourceCode")
            }
            | {
                wo["turningMachineCode"]
                for wo in work_orders
                if wo.get("turningMachineCode")
            }
            | {
                mo["machineCode"]
                for wo in work_orders
                for mo in (wo.get("turningMachineOutputs") or ())
                if mo.get("machineCode")
            }
            | {
                stage["lastMachineCode"]
                for stage_list in stages_by_wo.values()
                for stage in stage_list
                if stage.get("workCenterCode") == "010" and stage.get("lastMachineCode")
            }
        )
        non_piston_machine_activities = _query_non_piston_machine_activities(
            conn, piston_lathe_codes, started_at
        )
    else:
        route_steps = []
        machine_stoppages = []
        shift_roster = []
        call_off_releases = []
        non_piston_machine_activities = []

    finished_at = datetime.now(ISTANBUL)
    return {
        "schemaVersion": 1,
        "area": area,
        "company": "17",
        "collectorId": collector_id,
        "triggerKind": trigger_kind,
        "requestId": request_id,
        "startedAt": started_at.isoformat(),
        "capturedAt": finished_at.isoformat(),
        "rawMaterialScope": raw_scope,
        "rawMaterials": raw_materials,
        **({} if is_filter else {"warehouseStocks": warehouse}),
        "productStocks": product_stocks,
        "workOrders": work_orders,
        "parameters": {
            "bomWeights": bom_weights,
            "cycleTimes": cycle_times,
            "resources": [res_map[k] for k in sorted(res_map)],
            "routeSteps": route_steps,
        },
        "machineStoppages": machine_stoppages,
        "shiftRoster": shift_roster,
        "callOffReleases": call_off_releases,
        "nonPistonMachineActivities": non_piston_machine_activities,
    }


def collect_piston_snapshot(
    conn,
    *,
    collector_id: str,
    trigger_kind: str,
    request_id: str | None = None,
) -> dict[str, Any]:
    return _collect_area_snapshot(
        conn,
        area="torna",
        collector_id=collector_id,
        trigger_kind=trigger_kind,
        request_id=request_id,
    )


def collect_cubuk_filtre_snapshot(
    conn,
    *,
    collector_id: str,
    trigger_kind: str,
    request_id: str | None = None,
) -> dict[str, Any]:
    return _collect_area_snapshot(
        conn,
        area="cubuk-filtre",
        collector_id=collector_id,
        trigger_kind=trigger_kind,
        request_id=request_id,
    )


def _http_post_json(
    url: str,
    token: str,
    payload: dict[str, Any],
    timeout: int = 30,
    area: str = "torna",
    compress: bool = False,
) -> dict[str, Any]:
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "X-CPM-Collector-Token": token,
        "X-Production-Area": area,
    }
    if compress:
        body = gzip.compress(body, compresslevel=6)
        headers["Content-Encoding"] = "gzip"
    req = Request(
        url,
        data=body,
        method="POST",
        headers=headers,
    )
    with urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _area_scoped_path(base_path: str | Path, area: str) -> Path:
    base = Path(base_path)
    if area == "torna":
        return base
    return base.with_name(f"{base.stem}-{area}{base.suffix}")


def _parse_areas(raw_areas: str) -> list[str]:
    areas: list[str] = []
    for raw_area in raw_areas.split(","):
        cleaned = raw_area.strip()
        if not cleaned:
            continue
        if cleaned not in VALID_AREAS:
            raise ValueError(f"Geçersiz üretim alanı: {cleaned}")
        if cleaned not in areas:
            areas.append(cleaned)
    if not areas:
        raise ValueError("En az bir üretim alanı belirtilmelidir.")
    return areas


def _save_pending_queue(queue_file: Path, payload: dict[str, Any]) -> None:
    queue_file.parent.mkdir(parents=True, exist_ok=True)
    tmp = queue_file.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    os.chmod(tmp, 0o600)
    tmp.replace(queue_file)


def _flush_pending_queue(queue_file: Path, api_url: str, token: str, area: str = "torna") -> bool:
    if not queue_file.is_file():
        return False
    try:
        payload = json.loads(queue_file.read_text(encoding="utf-8"))
        payload_area = str(payload.get("area") or area)
        res = _http_post_json(
            f"{api_url}/cpm/collector/ingest",
            token,
            payload,
            timeout=60,
            area=payload_area,
            compress=True,
        )
        queue_file.unlink(missing_ok=True)
        logger.info("Kuyruktaki CPM snapshot yüklendi (%s): snapshotId=%s", payload_area, res.get("snapshotId"))
        return True
    except Exception as exc:
        logger.warning("Kuyruktaki snapshot gönderilemedi (%s, sonraki döngüde tekrar denenecek): %s", area, exc)
        return False


def run_once(
    *,
    args: argparse.Namespace,
    sql_user: str,
    sql_password: str,
    collector_token: str,
    cert_path: Path,
    openssl_conf: Path,
    empty_ca_dir: Path,
    trigger_kind: str,
    request_id: str | None = None,
    area: str = "torna",
) -> bool:
    if not args.skip_vpn_check and not _check_vpn_route(args.sql_server):
        msg = "SELSA VPN tüneli (ppp) kapalı olduğu için CPM okunamadı."
        logger.warning("%s (area=%s)", msg, area)
        if args.api_url and collector_token:
            try:
                _http_post_json(
                    f"{args.api_url}/cpm/collector/failure",
                    collector_token,
                    {
                        "collectorId": args.collector_id,
                        "area": area,
                        "triggerKind": trigger_kind,
                        "requestId": request_id,
                        "errorCode": "vpn-closed",
                        "errorMessage": msg,
                    },
                    area=area,
                )
            except Exception as exc:
                logger.warning("Hata bildirimi gönderilemedi (%s): %s", area, exc)
        return False

    try:
        conn = _connect_pinned_tds(
            server=args.sql_server,
            port=args.sql_port,
            database=args.sql_database,
            user=sql_user,
            password=sql_password,
            cert_path=cert_path,
            openssl_conf=openssl_conf,
            empty_ca_dir=empty_ca_dir,
            expected_pin=args.cert_pin,
        )
        try:
            collect_fn = collect_cubuk_filtre_snapshot if area == "cubuk-filtre" else collect_piston_snapshot
            payload = collect_fn(
                conn,
                collector_id=args.collector_id,
                trigger_kind=trigger_kind,
                request_id=request_id,
            )
        finally:
            conn.close()
    except Exception as exc:
        safe_msg = _safe_error(exc, (sql_user, sql_password, collector_token))
        logger.error("CPM SQL okuması başarısız (%s): %s", area, safe_msg)
        if args.api_url and collector_token:
            try:
                _http_post_json(
                    f"{args.api_url}/cpm/collector/failure",
                    collector_token,
                    {
                        "collectorId": args.collector_id,
                        "area": area,
                        "triggerKind": trigger_kind,
                        "requestId": request_id,
                        "errorCode": "sql-read-failed",
                        "errorMessage": safe_msg,
                    },
                    area=area,
                )
            except Exception as report_exc:
                logger.warning("SQL hata bildirimi gönderilemedi (%s): %s", area, report_exc)
        return False

    if args.output_json:
        multi_area = len(getattr(args, "_parsed_areas", [area])) > 1
        out_path = _area_scoped_path(args.output_json, area) if multi_area else Path(args.output_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        os.chmod(out_path, 0o600)
        logger.info(
            "Yerel snapshot yazıldı (%s): %s (hammadde=%d, ürün=%d, işEmri=%d, çevrim=%d)",
            area,
            out_path,
            len(payload["rawMaterials"]),
            len(payload["productStocks"]),
            len(payload["workOrders"]),
            len(payload["parameters"]["cycleTimes"]),
        )

    if args.api_url:
        try:
            res = _http_post_json(
                f"{args.api_url}/cpm/collector/ingest",
                collector_token,
                payload,
                timeout=60,
                area=area,
                compress=True,
            )
            logger.info(
                "CPM snapshot yüklendi (%s · %s): snapshotId=%s deduplicated=%s counts=%s",
                area,
                trigger_kind,
                res.get("snapshotId"),
                res.get("deduplicated"),
                res.get("counts"),
            )
            return True
        except (HTTPError, URLError, Exception) as exc:
            safe_msg = _safe_error(exc, (sql_user, sql_password, collector_token))
            logger.error("Snapshot yüklemesi başarısız (%s, yerel kuyruğa alındı): %s", area, safe_msg)
            _save_pending_queue(_area_scoped_path(args.queue_file, area), payload)
            return False

    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only CPM Collector (15m schedule + on-demand)")
    parser.add_argument("--api-url", default=os.getenv("CPM_API_URL", "").rstrip("/"), help="Target API base URL ending with /api")
    parser.add_argument("--collector-id", default=os.getenv("CPM_COLLECTOR_ID", DEFAULT_COLLECTOR_ID))
    parser.add_argument("--areas", default=os.getenv("CPM_COLLECTOR_AREAS", "torna,cubuk-filtre"), help="Comma-separated areas: torna,cubuk-filtre")
    env_default = Path(__file__).resolve().with_name(".env")
    if sys.platform == "darwin" and not env_default.is_file():
        env_default = Path.home() / "Developer/planning-automation/backend/.env"
    parser.add_argument("--env-file", default=os.getenv("CPM_ENV_FILE", str(env_default)))
    parser.add_argument("--sql-server", default=os.getenv("CPM_SQL_SERVER", DEFAULT_SQL_SERVER))
    parser.add_argument("--sql-port", type=int, default=int(os.getenv("CPM_SQL_PORT", str(DEFAULT_SQL_PORT))))
    parser.add_argument("--sql-database", default=os.getenv("CPM_SQL_DATABASE", DEFAULT_SQL_DATABASE))
    parser.add_argument("--cert-file", default=None)
    parser.add_argument("--openssl-conf", default=None)
    parser.add_argument("--cert-pin", default=os.getenv("CPM_SQL_CERT_PIN", DEFAULT_CERT_PIN))
    parser.add_argument("--interval-seconds", type=int, default=int(os.getenv("CPM_REFRESH_INTERVAL_SECONDS", str(DEFAULT_INTERVAL_SECONDS))))
    parser.add_argument("--heartbeat-seconds", type=int, default=DEFAULT_HEARTBEAT_SECONDS)
    parser.add_argument("--queue-file", default=os.getenv("CPM_QUEUE_FILE", str(Path.home() / ".selsa-cpm-collector-queue.json")))
    parser.add_argument("--output-json", default="", help="Optional private file path to write collected JSON")
    parser.add_argument("--skip-vpn-check", action="store_true", help="Skip macOS ppp route check (for internal LAN hosts)")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--once", action="store_true", help="Collect once and exit")
    mode.add_argument("--daemon", action="store_true", help="Run continuously (15m auto + on-demand polling)")
    args = parser.parse_args()

    try:
        areas = _parse_areas(args.areas)
    except ValueError as exc:
        logger.error("%s", exc)
        return 2
    args._parsed_areas = areas

    dotenv_vals = _load_dotenv_file(Path(args.env_file))
    sql_user = os.getenv("SELSA_CPM_USER_NAME") or dotenv_vals.get("SELSA_CPM_USER_NAME", "")
    sql_password = os.getenv("SELSA_CPM_PASSWORD") or dotenv_vals.get("SELSA_CPM_PASSWORD", "")
    collector_token = os.getenv("CPM_COLLECTOR_TOKEN") or dotenv_vals.get("CPM_COLLECTOR_TOKEN", "")
    if not sql_user or not sql_password:
        logger.error("SELSA_CPM_USER_NAME ve SELSA_CPM_PASSWORD tanımlı olmalıdır.")
        return 2
    if args.api_url and not collector_token:
        logger.error("--api-url kullanıldığında CPM_COLLECTOR_TOKEN tanımlı olmalıdır.")
        return 2

    cert_path, openssl_conf, empty_ca_dir = _resolve_runtime_paths(args.cert_file, args.openssl_conf)

    if args.once:
        all_ok = True
        for area in areas:
            ok = run_once(
                args=args,
                sql_user=sql_user,
                sql_password=sql_password,
                collector_token=collector_token,
                cert_path=cert_path,
                openssl_conf=openssl_conf,
                empty_ca_dir=empty_ca_dir,
                trigger_kind="manual",
                area=area,
            )
            all_ok = all_ok and ok
        return 0 if all_ok else 1

    # Daemon mode: 15-minute schedule + 15-second heartbeat/on-demand polling
    if not args.api_url:
        logger.error("--daemon modu için --api-url zorunludur.")
        return 2

    base_interval = max(60, args.interval_seconds)
    hb_interval = max(5, args.heartbeat_seconds)
    interval_by_area = {area: base_interval for area in areas}
    next_run_mono_by_area = {area: 0.0 for area in areas}  # run immediately on startup when VPN is open
    last_error_by_area: dict[str, str | None] = {area: None for area in areas}
    prev_vpn_ok = False

    logger.info(
        "CPM collector başlatıldı: collectorId=%s areas=%s api=%s interval=%ds heartbeat=%ds",
        args.collector_id,
        ",".join(areas),
        args.api_url,
        base_interval,
        hb_interval,
    )
    while True:
        vpn_ok = args.skip_vpn_check or _check_vpn_route(args.sql_server)
        if vpn_ok and not prev_vpn_ok:
            # Pull immediately as soon as VPN transitions from closed -> open.
            for area in areas:
                next_run_mono_by_area[area] = 0.0
        prev_vpn_ok = vpn_ok

        for area in areas:
            now_mono = time.monotonic()
            area_interval = interval_by_area[area]
            next_sched_dt = datetime.now(ISTANBUL) + timedelta(
                seconds=max(0, int(next_run_mono_by_area[area] - now_mono))
            )

            if _flush_pending_queue(_area_scoped_path(args.queue_file, area), args.api_url, collector_token, area=area):
                last_error_by_area[area] = None

            pending_req = None
            try:
                hb_res = _http_post_json(
                    f"{args.api_url}/cpm/collector/heartbeat",
                    collector_token,
                    {
                        "collectorId": args.collector_id,
                        "area": area,
                        "vpnConnected": vpn_ok,
                        "intervalSeconds": area_interval,
                        "nextScheduledAt": next_sched_dt.isoformat(),
                        "lastError": last_error_by_area[area],
                    },
                    timeout=15,
                    area=area,
                )
                pending_req = hb_res.get("pendingRequest")
                server_interval = hb_res.get("refreshIntervalSeconds")
                if isinstance(server_interval, int) and server_interval >= 60:
                    interval_by_area[area] = server_interval
                    area_interval = server_interval
            except Exception as exc:
                logger.warning("Heartbeat başarısız (%s): %s", area, _safe_error(exc, (sql_user, sql_password, collector_token)))

            if pending_req and vpn_ok:
                req_id = pending_req.get("requestId")
                logger.info("On-demand CPM yenileme isteği alındı (%s): requestId=%s", area, req_id)
                ok = run_once(
                    args=args,
                    sql_user=sql_user,
                    sql_password=sql_password,
                    collector_token=collector_token,
                    cert_path=cert_path,
                    openssl_conf=openssl_conf,
                    empty_ca_dir=empty_ca_dir,
                    trigger_kind="on-demand",
                    request_id=req_id,
                    area=area,
                )
                last_error_by_area[area] = None if ok else "On-demand CPM okuması başarısız."
                if ok:
                    next_run_mono_by_area[area] = time.monotonic() + area_interval
            elif now_mono >= next_run_mono_by_area[area]:
                if vpn_ok:
                    ok = run_once(
                        args=args,
                        sql_user=sql_user,
                        sql_password=sql_password,
                        collector_token=collector_token,
                        cert_path=cert_path,
                        openssl_conf=openssl_conf,
                        empty_ca_dir=empty_ca_dir,
                        trigger_kind="scheduled-15m",
                        area=area,
                    )
                    last_error_by_area[area] = None if ok else "Planlı 15 dk CPM okuması başarısız."
                else:
                    last_error_by_area[area] = "SELSA VPN tüneli kapalı."
                    logger.info("Planlı okuma atlandı (%s): VPN kapalı.", area)
                next_run_mono_by_area[area] = time.monotonic() + area_interval

        time.sleep(hb_interval)


if __name__ == "__main__":
    raise SystemExit(main())
