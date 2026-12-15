from __future__ import annotations

import concurrent.futures
import fcntl
import fnmatch
import base64
import hashlib
import secrets
import io
import csv
import gzip
import ipaddress
import json
import os
import re
import shutil
import socket
import struct
import tempfile
import threading
import time
import urllib.error
import urllib.request
import urllib.parse
import zipfile
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

from eos_forecast import (
    build_eos_pvforecast_import, extract_eos_series_values,
    eos_forecast_matches, eos_forecast_coverage, genetic_control_hours, planning_status, solcast_query_window, validate_forecast_window,
)
from archive_validation import extract_archive, validate_archive
from component_layout import component_source
from config_import import preview_import, MAX_REQUEST as IMPORT_MAX_REQUEST
from eos_audit import create_audit
import eos_device_compat as eos_compat
from community_store import StoreCommandError, prepare_repository

PORT = 8099
_release = json.loads(Path(__file__).with_name("release_version.json").read_text())
ASSISTANT_VERSION = _release["version"]
PAYLOAD_VERSION = _release.get("payload_version", ASSISTANT_VERSION)
PV_MANAGER_CONFIG_SCHEMA = 13
SETUP_PLAN_VERSION = 2
SUPERVISOR = "http://supervisor"
TOKEN = os.environ.get("SUPERVISOR_TOKEN", "")
def _resolve_config_dir() -> Path:
    explicit = os.environ.get("HA_CONFIG_DIR")
    if explicit:
        return Path(explicit)
    for candidate in (Path("/homeassistant"), Path("/config")):
        if (candidate / ".storage").is_dir() or (candidate / "configuration.yaml").exists():
            return candidate
    return Path("/homeassistant")

CONFIG_DIR = _resolve_config_dir()
PUBLIC_FRONTEND_BUNDLE = CONFIG_DIR / "www" / "pv_manager" / ("pv-manager-cards-v" + PAYLOAD_VERSION.replace(".", "") + ".js")
DATA_DIR = Path("/data")
STATE_DIR = CONFIG_DIR / "pv_manager_setup"
STATE_FILE = STATE_DIR / "state.json"
PENDING_PLAN = STATE_DIR / "pending_setup.json"
DRAFT_FILE = STATE_DIR / "draft.json"
DECISION_LOG_DIR = CONFIG_DIR / "pv_manager_decision_logs"
DECISION_LOG_CONFIG = CONFIG_DIR / "pv_manager_logging.json"
THERMAL_LOG_DIR = CONFIG_DIR / "pv_manager_thermal_logs"
DECISION_LOG_DEFAULTS = {
    "enabled": True,
    "mode": "detail",
    "retention_days": 14,
    "max_mb": 100,
    "snapshot_minutes": 5,
    "thermal_enabled": True, "thermal_months": 24, "thermal_max_mb": 50,
}
LAST_SELECTION_RAW = STATE_DIR / "last_selection_raw.json"
EOS_SETUP_FILE = STATE_DIR / "eos_setup.json"
EOS_BACKUP_DIR = STATE_DIR / "eos_backups"
EOS_LAST_WRITE_FILE = STATE_DIR / "eos_last_write.json"
EOS_FORECAST_SYNC_FILE = STATE_DIR / "eos_forecast_sync.json"
EOS_AUDIT_DIR = STATE_DIR / "eos_audits"
EOS_AUDIT_LAST_FILE = STATE_DIR / "eos_audit_last.json"
EOS_AUDIT_LOCK = threading.Lock()
EOS_API_PORT = 8503
SHELLY_PHASE_SCRIPT_TEMPLATE = Path("/app/shelly_phase_switch.js")
SHELLY_PHASE_SCRIPT_NAME = "PV Manager Phase Switch"
SHELLY_CREDENTIALS_FILE = STATE_DIR / "shelly_credentials.json"
SHELLY_EM_GEN4_MODEL = "S4EM-002CXCEU"
SHELLY_PASSWORD_LENGTH = 24
SHELLY_PHASE_SCRIPT_MAX_BYTES = 14500
SHELLY_PHASE_UPLOAD_CHUNK_BYTES = 960
SHELLY_PHASE_UPLOAD_PAUSE_SECONDS = 0.08
EOS_DEVICE_COLLECTIONS = ("batteries", "electric_vehicles", "inverters", "home_appliances")
EOS_STATIC_DEVICE_FIELDS = {
    "batteries": (
        "capacity_wh", "charging_efficiency", "discharging_efficiency",
        "levelized_cost_of_storage_kwh", "max_charge_power_w",
        "min_charge_power_w", "charge_rates", "min_soc_percentage",
        "max_soc_percentage",
    ),
    "electric_vehicles": (
        "capacity_wh", "charging_efficiency", "discharging_efficiency",
        "levelized_cost_of_storage_kwh", "max_charge_power_w",
        "min_charge_power_w", "charge_rates", "min_soc_percentage",
        "max_soc_percentage",
    ),
    "inverters": (
        "max_power_w", "battery_id", "ac_to_dc_efficiency",
        "dc_to_ac_efficiency", "max_ac_charge_power_w",
    ),
    "home_appliances": ("consumption_wh", "duration_h"),
}
EOS_HA_ADAPTER_FIELDS = {
    "config_entity_ids",
    "load_emr_entity_ids",
    "grid_export_emr_entity_ids",
    "grid_import_emr_entity_ids",
    "pv_production_emr_entity_ids",
    "device_measurement_entity_ids",
    "device_instruction_entity_ids",
    "solution_entity_ids",
}
def _resolve_payload() -> Path:
    for candidate in (
        Path("/opt/pv_manager/pv_manager_payload.zip"),
        Path("/opt/opt/pv_manager/pv_manager_payload.zip"),
    ):
        if candidate.exists():
            return candidate
    return Path("/opt/pv_manager/pv_manager_payload.zip")

PAYLOAD = _resolve_payload()
HACS_REPO = "https://github.com/hacs/addons"
EOS_REPO = "https://github.com/Akkudoktor-EOS/EOS"
MAX_DOWNLOAD = 50 * 1024 * 1024
MAX_UPLOAD = 50 * 1024 * 1024
MAX_UPLOAD_UNCOMPRESSED = 200 * 1024 * 1024
MAX_NETWORK_SCAN_HOSTS = 512
MAX_NETWORK_SCAN_WORKERS = 48
CONFIG_FLOW_MAX_STEPS = 12

BATTERY_SETUP_DEFAULTS: dict[str, Any] = {
    "managed_min_soc": 10.0,
    "managed_max_soc": 100.0,
    "temperature_soc_control_enabled": False,
    "temperature_cold_enter_c": 5.0,
    "temperature_cold_exit_c": 10.0,
    "temperature_cold_min_soc": 10.0,
    "temperature_cold_max_soc": 90.0,
    "temperature_hot_enter_c": 35.0,
    "temperature_hot_exit_c": 30.0,
    "temperature_hot_min_soc": 15.0,
    "temperature_hot_max_soc": 85.0,
}


def _clamp(value: Any, minimum: float, maximum: float, fallback: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = fallback
    return max(minimum, min(maximum, number))


def _clean_battery_settings(item: dict[str, Any]) -> dict[str, Any]:
    """Validate the battery operating window stored in a setup plan."""

    out = dict(BATTERY_SETUP_DEFAULTS)
    for key, default in BATTERY_SETUP_DEFAULTS.items():
        if key == "temperature_soc_control_enabled":
            raw = item.get(key, default)
            out[key] = raw if isinstance(raw, bool) else str(raw).lower() in {"1", "true", "yes", "on"}
        elif key.endswith("_soc"):
            out[key] = _clamp(item.get(key), 0.0, 100.0, float(default))
        else:
            out[key] = _clamp(item.get(key), -40.0, 80.0, float(default))

    for prefix in ("managed", "temperature_cold", "temperature_hot"):
        min_key = f"{prefix}_min_soc" if prefix != "managed" else "managed_min_soc"
        max_key = f"{prefix}_max_soc" if prefix != "managed" else "managed_max_soc"
        if out[min_key] > out[max_key]:
            raise RuntimeError(f"Ungültiges SoC-Fenster: {min_key} darf nicht größer als {max_key} sein")
    if out["temperature_cold_exit_c"] <= out["temperature_cold_enter_c"]:
        raise RuntimeError("Kalt-Hysterese ungültig: Austritt muss über Eintritt liegen")
    if out["temperature_hot_exit_c"] >= out["temperature_hot_enter_c"]:
        raise RuntimeError("Warm-Hysterese ungültig: Austritt muss unter Eintritt liegen")
    return out
OPTIONS_FILE = DATA_DIR / "options.json"



def _json_load(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, TypeError):
        return default



def _options() -> dict[str, Any]:
    values = _json_load(OPTIONS_FILE, {})
    return values if isinstance(values, dict) else {}


_STATE_WRITE_LOCK = threading.RLock()
# Core consumes one pending plan; protect this handoff from another browser tab.
_PLAN_HANDOFF_LOCK = threading.RLock()


def _atomic_json_write(path: Path, payload: Any) -> None:
    """Atomically write JSON so threaded requests never expose partial files."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp-{os.getpid()}-{threading.get_ident()}")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, path)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def _redact_setup_secrets(value: Any, key: str = "") -> Any:
    lowered = key.casefold()
    if key and any(part in lowered for part in ("password", "secret", "token", "api_key", "apikey")):
        return "**REDACTED**" if value not in (None, "") else value
    if isinstance(value, dict):
        return {str(k): _redact_setup_secrets(v, str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [_redact_setup_secrets(item) for item in value]
    return value


def _save_state(update: dict[str, Any]) -> dict[str, Any]:
    with _STATE_WRITE_LOCK:
        current = _json_load(STATE_FILE, {})
        current.update(update)
        current["updated_at"] = datetime.now(timezone.utc).isoformat()
        _atomic_json_write(STATE_FILE, current)
        return current


def _api(path: str, method: str = "GET", payload: Any | None = None, timeout: float = 30.0) -> Any:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}
    req = urllib.request.Request(f"{SUPERVISOR}{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            detail = json.loads(raw.decode("utf-8", "replace"))
        except Exception:
            detail = raw.decode("utf-8", "replace")
        raise RuntimeError(f"Supervisor {method} {path}: HTTP {exc.code}: {detail}") from exc
    if not raw:
        return {}
    result = json.loads(raw.decode("utf-8"))
    return result.get("data", result) if isinstance(result, dict) else result


def _core_request(
    path: str,
    method: str = "GET",
    payload: Any | None = None,
    timeout: float = 20.0,
) -> Any:
    """Call Home Assistant Core through the Supervisor proxy."""

    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}
    req = urllib.request.Request(
        f"{SUPERVISOR}/core/api/{path.lstrip('/')}",
        data=data,
        headers=headers,
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        text = raw.decode("utf-8", "replace")
        try:
            detail = json.loads(text)
        except Exception:
            detail = text
        raise RuntimeError(
            f"Home Assistant {method} {path}: HTTP {exc.code}: {detail}"
        ) from exc
    return json.loads(raw.decode("utf-8")) if raw else {}


def _core_api(path: str, timeout: float = 20.0) -> Any:
    return _core_request(path, timeout=timeout)


def _plain_http_json(
    base_url: str,
    method: str,
    path: str,
    payload: Any | None = None,
    timeout: float = 10.0,
) -> Any:
    """Call a local/external JSON REST endpoint without exposing it to the browser."""

    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}{path}",
        data=data,
        headers=headers,
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:1200]
        raise RuntimeError(f"EOS {method} {path}: HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"EOS {method} {path}: {exc.reason}") from exc
    if not raw:
        return {}
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"EOS {method} {path}: ungültige JSON-Antwort") from exc


def _eos_addon_info() -> dict[str, Any]:
    """Return installed official EOS add-on metadata when available."""

    addon = _find_addon(EOS_REPO, "eos", "Akkudoktor-EOS")
    if not addon:
        return {}
    slug = str(addon.get("slug") or "")
    if not slug:
        return {}
    for endpoint in (f"/addons/{slug}/info", f"/addons/{slug}"):
        try:
            info = _api(endpoint)
            if isinstance(info, dict):
                return {"slug": slug, **info}
        except Exception:
            continue
    return {"slug": slug}


def _eos_candidates() -> list[str]:
    info = _eos_addon_info()
    values: list[str] = []
    hostname = str(info.get("hostname") or "").strip()
    ip_address = str(info.get("ip_address") or "").strip()
    slug = str(info.get("slug") or "").strip()
    if hostname:
        values.append(f"http://{hostname}:{EOS_API_PORT}")
    if ip_address:
        values.append(f"http://{ip_address}:{EOS_API_PORT}")
    if slug:
        values.append(f"http://{slug}:{EOS_API_PORT}")
    network = info.get("network") if isinstance(info.get("network"), dict) else {}
    mapped = network.get(f"{EOS_API_PORT}/tcp") if isinstance(network, dict) else None
    try:
        if mapped:
            values.append(f"http://172.30.32.1:{int(mapped)}")
    except (TypeError, ValueError):
        pass
    # Useful fallbacks for external/manual EOS installs on the HA host.
    values.extend([
        f"http://172.30.32.1:{EOS_API_PORT}",
        f"http://homeassistant.local:{EOS_API_PORT}",
    ])
    return list(dict.fromkeys(values))


def _eos_connection() -> tuple[str, dict[str, Any], dict[str, Any]]:
    failures: list[str] = []
    for base_url in _eos_candidates():
        try:
            health = _plain_http_json(base_url, "GET", "/v1/health", timeout=4)
            config = _plain_http_json(base_url, "GET", "/v1/config", timeout=6)
            if not isinstance(config, dict):
                raise RuntimeError("/v1/config liefert kein JSON-Objekt")
            return base_url, health if isinstance(health, dict) else {}, config
        except Exception as exc:
            failures.append(f"{base_url}: {exc}")
    detail = "; ".join(failures[-3:]) if failures else "keine EOS-Adresse gefunden"
    raise RuntimeError(f"Akkudoktor-EOS REST API nicht erreichbar: {detail}")


def _eos_schema_info(base_url: str) -> dict[str, Any]:
    """Read the schema of the actually running EOS instance.

    0.1.14 deliberately derives capabilities/defaults from the installed EOS
    instead of assuming a fixed development version.
    """

    try:
        spec = _plain_http_json(base_url, "GET", "/openapi.json", timeout=8)
    except Exception as exc:
        return {"available": False, "error": str(exc), "collections": {}, "version": None}
    if not isinstance(spec, dict):
        return {"available": False, "error": "EOS OpenAPI ist kein JSON-Objekt", "collections": {}, "version": None}
    schemas = ((spec.get("components") or {}).get("schemas") or {}) if isinstance(spec.get("components"), dict) else {}

    def schema_ref(ref: str) -> dict[str, Any]:
        name = str(ref or "").split("/")[-1]
        value = schemas.get(name, {}) if isinstance(schemas, dict) else {}
        return value if isinstance(value, dict) else {}

    devices_schema = (schemas.get("DevicesCommonSettings-Input") or schemas.get("DevicesCommonSettings") or {}) if isinstance(schemas, dict) else {}
    properties = devices_schema.get("properties", {}) if isinstance(devices_schema, dict) else {}
    collections: dict[str, Any] = {}
    for collection in EOS_DEVICE_COLLECTIONS:
        prop = properties.get(collection, {}) if isinstance(properties, dict) else {}
        options = prop.get("anyOf", []) if isinstance(prop, dict) else []
        if not options:
            options = [prop]
        array_schema = next((x for x in options if isinstance(x, dict) and x.get("type") == "array"), {})
        map_schema = next((x for x in options if isinstance(x, dict) and
                           (x.get("type") == "object" or "additionalProperties" in x)), {})
        format_kind = "map" if map_schema else "list" if array_schema else "unknown"
        item_ref = (
            ((map_schema.get("additionalProperties") or {}).get("$ref")
             if isinstance(map_schema.get("additionalProperties"), dict) else None)
            if map_schema else
            ((array_schema.get("items") or {}).get("$ref")
             if isinstance(array_schema.get("items"), dict) else None)
        )
        item_schema = schema_ref(str(item_ref or ""))
        item_props = eos_compat.schema_fields(spec, collection) or (item_schema.get("properties", {}) if isinstance(item_schema, dict) else {})
        required = set(item_schema.get("required") or []) if isinstance(item_schema, dict) else set()
        fields: dict[str, Any] = {}
        for name, info in item_props.items() if isinstance(item_props, dict) else []:
            if not isinstance(info, dict) or info.get("readOnly"):
                continue
            field = {
                "required": name in required,
                "description": str(info.get("description") or ""),
            }
            if "default" in info:
                field["default"] = info.get("default")
            for key in ("type", "minimum", "maximum", "exclusiveMinimum"):
                if key in info:
                    field[key] = info.get(key)
            if "anyOf" in info:
                field["nullable"] = any(isinstance(x, dict) and x.get("type") == "null" for x in info.get("anyOf", []))
            fields[str(name)] = field
        collections[collection] = {
            "format": format_kind,
            "supported": bool(item_schema),
            "schema": str(item_ref or "").split("/")[-1] or None,
            "fields": fields,
            "profiled": "profile_adjustment" in item_props,
        }
    info = spec.get("info") if isinstance(spec.get("info"), dict) else {}
    return {
        "available": True,
        "version": info.get("version"),
        "collections": collections,
        "heat_pumps_native": any(k in properties for k in ("heat_pumps", "heat_sources")) if isinstance(properties, dict) else False,
        "native_run_supported": "post" in (spec.get("paths") or {}).get("/v1/energy-management/run", {}),
    }


def _validate_eos_configuration(
    devices: Any,
    *,
    current_config: dict[str, Any] | None = None,
    schema: dict[str, Any] | None = None,
    pv_setup: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate a staged EOS device configuration without modifying EOS."""

    clean = _clean_eos_devices(devices)
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    seen: dict[str, str] = {}
    for collection in EOS_DEVICE_COLLECTIONS:
        for index, item in enumerate(clean.get(collection, [])):
            device_id = str(item.get("device_id") or "").strip()
            path = f"devices/{collection}/{index}"
            if not device_id:
                errors.append({"path": path, "message": "device_id fehlt"})
                continue
            if device_id in seen:
                errors.append({"path": path, "message": f"device_id '{device_id}' ist bereits unter {seen[device_id]} vorhanden"})
            else:
                seen[device_id] = collection

            # The installed EOS has defaults for battery/EV capacity. For PV
            # Manager imports we refuse to silently turn that default into a
            # real hardware rating.
            if collection in {"batteries", "electric_vehicles"}:
                capacity = item.get("capacity_wh")
                try:
                    valid_capacity = float(capacity) > 0
                except (TypeError, ValueError):
                    valid_capacity = False
                if not valid_capacity:
                    issue = {
                        "path": f"{path}/capacity_wh",
                        "message": f"{device_id}: Akkukapazität fehlt. Bitte im Entwurf in kWh eintragen; EOS würde sonst einen Default verwenden",
                    }
                    (errors if device_id.startswith("pv_manager_") else warnings).append(issue)
                for field in (
                    ("max_charge_power_w",),
                    (("min_charge_power_w",) if collection == "electric_vehicles" else ()),
                ):
                    for power_field in field:
                        try:
                            valid_power = float(item.get(power_field)) > 0
                        except (TypeError, ValueError):
                            valid_power = False
                        if not valid_power:
                            errors.append({
                                "path": f"{path}/{power_field}",
                                "message": f"{device_id}: {power_field} fehlt oder ist nicht > 0; EOS-Default ist nicht zulässig",
                            })
                if collection == "electric_vehicles":
                    try:
                        minimum_power = float(item.get("min_charge_power_w"))
                        maximum_power = float(item.get("max_charge_power_w"))
                    except (TypeError, ValueError):
                        minimum_power = maximum_power = 0.0
                    if minimum_power > maximum_power > 0:
                        errors.append({
                            "path": f"{path}/min_charge_power_w",
                            "message": f"{device_id}: minimale Ladeleistung ist größer als die maximale Ladeleistung",
                        })
                    rates = item.get("charge_rates")
                    if not isinstance(rates, list) or not rates:
                        errors.append({
                            "path": f"{path}/charge_rates",
                            "message": f"{device_id}: diskrete Ladestufen fehlen",
                        })
                    else:
                        try:
                            clean_rates = [float(rate) for rate in rates]
                        except (TypeError, ValueError):
                            clean_rates = []
                        if (
                            not clean_rates
                            or any(rate < 0 or rate > 1 for rate in clean_rates)
                            or 0.0 not in clean_rates
                            or max(clean_rates) != 1.0
                        ):
                            errors.append({
                                "path": f"{path}/charge_rates",
                                "message": f"{device_id}: Ladestufen müssen gültige Faktoren von 0 bis 1 einschließlich 0 und 1 sein",
                            })
                for efficiency_field in ("charging_efficiency", "discharging_efficiency"):
                    if item.get(efficiency_field) is None:
                        continue
                    try:
                        efficiency = float(item.get(efficiency_field))
                    except (TypeError, ValueError):
                        efficiency = 0.0
                    if not 0 < efficiency <= 1:
                        errors.append({
                            "path": f"{path}/{efficiency_field}",
                            "message": f"{device_id}: {efficiency_field} muss als Faktor zwischen 0 und 1 vorliegen",
                        })
            if collection == "inverters":
                for field in ("ac_to_dc_efficiency", "dc_to_ac_efficiency"):
                    if item.get(field) is None:
                        continue
                    try:
                        factor = float(item[field])
                    except (TypeError, ValueError):
                        factor = -1
                    if not (0 < factor <= 1 or (field == "ac_to_dc_efficiency" and factor == 0)):
                        errors.append({"path": f"{path}/{field}", "message": f"{device_id}: ungültiger Wirkungsgrad {field}"})
                try:
                    valid_inverter_power = float(item.get("max_power_w")) > 0
                except (TypeError, ValueError):
                    valid_inverter_power = False
                if not valid_inverter_power:
                    errors.append({
                        "path": f"{path}/max_power_w",
                        "message": f"{device_id}: Wechselrichter-Maximalleistung fehlt oder ist nicht > 0",
                    })
            if collection == "home_appliances":
                for field in ("consumption_wh", "duration_h"):
                    try:
                        okay = float(item.get(field)) > 0
                    except (TypeError, ValueError):
                        okay = False
                    if not okay:
                        errors.append({"path": f"{path}/{field}", "message": f"{field} muss > 0 sein"})

    battery_ids = {str(x.get("device_id")) for x in clean.get("batteries", []) if isinstance(x, dict) and x.get("device_id")}
    for index, inverter in enumerate(clean.get("inverters", [])):
        battery_id = str(inverter.get("battery_id") or "").strip()
        if battery_id and battery_id not in battery_ids:
            errors.append({
                "path": f"devices/inverters/{index}/battery_id",
                "message": f"Batterie '{battery_id}' existiert im Entwurf nicht",
            })

    current = current_config if isinstance(current_config, dict) else {}
    if eos_compat.ohmrakel_config(current):
        linked = [x.get("battery_id") for x in clean.get("inverters", []) if x.get("battery_id")]
        if len(linked) != len(set(linked)) or set(linked) != battery_ids:
            errors.append({"path":"devices/inverters/battery_id", "message":"OHMRAKEL42: Jeder Hausspeicher muss genau einem Wechselrichter zugeordnet sein. PV-Wechselrichter ohne Speicher bleiben ohne battery_id."})
    adapter = current.get("adapter") if isinstance(current.get("adapter"), dict) else {}
    ha = adapter.get("homeassistant") if isinstance(adapter.get("homeassistant"), dict) else {}

    # Do not warn about stale measurement keys from the *old* EOS device list.
    # The write path asks EOS to regenerate measurement keys and then rebuilds the
    # HA map against that resulting list, dropping orphaned keys automatically.
    pv = pv_setup if isinstance(pv_setup, dict) else {}
    raw_bindings = pv.get("entity_bindings") if isinstance(pv.get("entity_bindings"), dict) else {}
    normalized_energy = raw_bindings.get("energy_counters") if isinstance(raw_bindings.get("energy_counters"), dict) else {}
    prospective_emr = {
        "load_emr_entity_ids": normalized_energy.get("energy_house_load_total"),
        "grid_export_emr_entity_ids": normalized_energy.get("energy_grid_export_total"),
        "grid_import_emr_entity_ids": normalized_energy.get("energy_grid_import_total"),
        "pv_production_emr_entity_ids": normalized_energy.get("energy_pv_production_total"),
    }
    for field, label in (
        ("load_emr_entity_ids", "Hausverbrauch-Energiezähler"),
        ("grid_export_emr_entity_ids", "Netzeinspeisung-Energiezähler"),
        ("grid_import_emr_entity_ids", "Netzbezug-Energiezähler"),
        ("pv_production_emr_entity_ids", "PV-Erzeugungs-Energiezähler"),
    ):
        pv_entity = prospective_emr.get(field)
        values = [str(pv_entity)] if pv_entity else (ha.get(field) if isinstance(ha.get(field), list) else [])
        if not values:
            target = errors if pv.get("available") else warnings
            target.append({
                "path": f"adapter/homeassistant/{field}",
                "message": f"{label} ist noch nicht mit EOS verbunden",
            })
        elif any(not str(entity).startswith("sensor.pv_manager_") for entity in values):
            target = errors if pv.get("available") else warnings
            target.append({
                "path": f"adapter/homeassistant/{field}",
                "message": f"{label} verwendet noch direkte Hersteller-/HA-Entitäten statt einer entkoppelten PV-Manager-Entität",
            })

    notes = pv.get("capability_notes") if isinstance(pv.get("capability_notes"), dict) else {}
    heat_pump_count = int(notes.get("heat_pumps_present") or 0)
    if heat_pump_count:
        warnings.append({
            "path": "devices/heat_pumps",
            "message": (f"{heat_pump_count} Wärmepumpe(n)/Klimagerät(e): EOS 0.4 native Wärmeplanung benötigt geprüfte heat_sources, COP-Kennfeld, Zone und Messschlüssel. Nur lokale optionale Vorwärmung ist freigegeben." if eos_compat.ohmrakel_config(current) else f"{heat_pump_count} Wärmepumpe(n)/Klimagerät(e) bleiben unter lokaler PV-Manager-Regelung."),
        })

    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "summary": _eos_device_summary(clean),
    }


def _pv_manager_eos_interface() -> dict[str, Any]:
    """Read the normalized EOS interface exposed by PV Manager through HA state."""

    try:
        states = _core_request("states", timeout=20)
    except Exception as exc:
        return {"available": False, "error": str(exc), "payload": {}}
    if not isinstance(states, list):
        return {"available": False, "error": "Home Assistant lieferte keine Zustandsliste", "payload": {}}
    candidates: list[dict[str, Any]] = []
    for state in states:
        if not isinstance(state, dict):
            continue
        attrs = state.get("attributes") if isinstance(state.get("attributes"), dict) else {}
        schema = str(attrs.get("schema") or "")
        friendly = str(attrs.get("friendly_name") or "").casefold()
        if schema.startswith("akkudoktoreos.devices.") or "eos mehrgeräte" in friendly:
            candidates.append(state)
    if not candidates:
        return {
            "available": False,
            "error": "PV Manager EOS Mehrgeräte-Schnittstelle ist noch nicht als HA-Sensor verfügbar",
            "payload": {},
        }
    state = candidates[0]
    attrs = dict(state.get("attributes") or {})
    attrs.pop("friendly_name", None)
    attrs.pop("icon", None)
    return {
        "available": True,
        "entity_id": str(state.get("entity_id") or ""),
        "payload": attrs,
    }


def _strip_eos_readonly_device(item: dict[str, Any]) -> dict[str, Any]:
    """Remove measurement-key output fields before sending EOS Settings input."""

    return {
        str(key): value
        for key, value in item.items()
        if not str(key).startswith("measurement_key")
        and str(key) != "measurement_keys"
        and not str(key).startswith(("_", "effective_"))
        and key != "capacity_estimate"
    }


def _eos_device_items(value: Any) -> list[dict[str, Any]]:
    """Normalize both legacy EOS lists and EOS 0.3 ID-keyed maps to UI lists."""

    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    if isinstance(value, dict):
        result: list[dict[str, Any]] = []
        for device_id, item in value.items():
            if isinstance(item, dict):
                copy = dict(item)
                copy.setdefault("device_id", str(device_id))
                result.append(copy)
        return result
    return []


def _eos_device_format(
    collection: str, *, schema: dict[str, Any] | None = None,
    current: dict[str, Any] | None = None,
) -> str:
    """Choose the installed EOS API collection format, never guessing list on 0.3."""

    shapes = (schema or {}).get("collections") or {}
    field = shapes.get(collection) if isinstance(shapes, dict) else None
    declared = field.get("format") if isinstance(field, dict) else None
    if declared in ("map", "list"):
        return declared
    current_devices = (current or {}).get("devices") or {}
    current_value = current_devices.get(collection) if isinstance(current_devices, dict) else None
    if isinstance(current_value, dict):
        return "map"
    if isinstance(current_value, list):
        return "list"
    raise RuntimeError(
        f"EOS-Geräteschema für {collection} konnte nicht erkannt werden. "
        "EOS OpenAPI /openapi.json prüfen; zum Schutz keine Geräte schreiben."
    )


def _eos_devices_as_lists(devices: Any) -> dict[str, Any]:
    """Expose legacy list-shaped draft to the existing Setup Assistant browser."""

    original = devices if isinstance(devices, dict) else {}
    result = dict(original)
    for collection in EOS_DEVICE_COLLECTIONS:
        result[collection] = [eos_compat.draft(collection, item) for item in _eos_device_items(original.get(collection))]
    return result


def _clean_eos_devices(devices: Any) -> dict[str, Any]:
    raw = devices if isinstance(devices, dict) else {}
    out: dict[str, Any] = {}
    for collection in EOS_DEVICE_COLLECTIONS:
        items = _eos_device_items(raw.get(collection))
        clean = [
            _strip_eos_readonly_device(eos_compat.draft(collection, item))
            for item in items
            if isinstance(item, dict) and str(item.get("device_id") or "").strip()
        ]
        out[collection] = clean
        out[f"max_{collection}"] = len(clean)
    return out


def _fill_missing_pv_device_values(
    pv_devices: dict[str, Any], current_devices: dict[str, Any]
) -> dict[str, Any]:
    """Keep reviewed static ratings when a provider cannot expose them live.

    Tesla Fleet, for example, exposes SoC but no nominal battery capacity.  A
    previously reviewed EOS value of 60000 Wh is therefore a legitimate source
    for a missing PV-Manager value; it remains visible and editable in the
    draft, while live measurements are never copied this way.
    """

    result = _clean_eos_devices(pv_devices)
    current = current_devices if isinstance(current_devices, dict) else {}
    for collection in EOS_DEVICE_COLLECTIONS:
        current_by_id = {
            str(item.get("device_id")): item
            for item in _eos_device_items(current.get(collection))
            if isinstance(item, dict) and item.get("device_id")
        }
        imported_by_id = {str(item.get("device_id")): item for item in _eos_device_items(pv_devices.get(collection))}
        for item in result.get(collection, []):
            if not isinstance(item, dict):
                continue
            previous = current_by_id.get(str(item.get("device_id") or ""))
            original = imported_by_id.get(str(item.get("device_id") or ""), {})
            if original.get("_eos_fallback_fields"):
                item["_eos_fallback_fields"] = list(original["_eos_fallback_fields"])
            if not isinstance(previous, dict):
                continue
            if eos_compat.profile_device(previous):
                for key in ("battery_profile", "inverter_profile", "profile_adjustment"):
                    if key in previous:
                        item.setdefault(key, previous[key])
            fallback_fields: list[str] = []
            for field in EOS_STATIC_DEVICE_FIELDS.get(collection, ()):
                if (
                    (field not in item or item.get(field) is None or field in original.get("_eos_fallback_fields", []))
                    and field in previous
                    and previous.get(field) is not None
                ):
                    item[field] = previous[field]
                    fallback_fields.append(field)
            if fallback_fields:
                item["_eos_fallback_fields"] = sorted(set(item.get("_eos_fallback_fields", []) + fallback_fields))
    return result


EOS_SETUP_DEFAULTS = {
    "batteries": {"charging_efficiency": 0.95, "discharging_efficiency": 0.95,
                  "levelized_cost_of_storage_kwh": 0.0},
    "electric_vehicles": {"charging_efficiency": 0.95, "discharging_efficiency": 0.95,
                          "levelized_cost_of_storage_kwh": 0.0},
    "inverters": {"ac_to_dc_efficiency": 0.95, "dc_to_ac_efficiency": 0.95},
}


def _prefill_eos_setup_defaults(devices: dict[str, Any]) -> dict[str, Any]:
    """Only fill missing model assumptions on PV Setup import; never invent ratings."""
    for collection, defaults in EOS_SETUP_DEFAULTS.items():
        profile_key = "inverter_profile" if collection == "inverters" else "battery_profile"
        generic = "generic-hybrid" if collection == "inverters" else "generic-lfp"
        for item in devices.get(collection, []):
            filled = []
            for field, value in defaults.items():
                # A reviewed named model keeps its real curves unless the user
                # explicitly enters a scalar override in the draft.
                if field.endswith("efficiency") and item.get(profile_key) not in (None, "", generic):
                    continue
                if item.get(field) is None:
                    item[field] = value
                    filled.append(field)
            if filled:
                item["_eos_default_fields"] = filled
    return devices


def _prepare_eos_efficiency_profiles(base_url: str, devices: dict[str, Any],
                                     schema: dict[str, Any], current: dict[str, Any]) -> list[str]:
    """Materialize reviewed scalar assumptions as private EOS profile copies.

    Never mutate a generic/vendor/shared source profile. Content-addressed copies
    are reusable and leave the old configuration safe to restore on failure.
    Called only by the explicit manual Setup write transaction.
    """
    prepared = []
    if eos_compat.ohmrakel_config(current):
        # rc4 supports explicit overrides without creating replacement profiles.
        return prepared
    for collection in EOS_SETUP_DEFAULTS:
        fields = ((schema.get("collections") or {}).get(collection) or {}).get("fields")
        if not eos_compat.uses_profiles(collection, current, fields):
            continue
        inverter = collection == "inverters"
        kind = "inverter" if inverter else "battery"
        key = "inverter_profile" if inverter else "battery_profile"
        generic = "generic-hybrid" if inverter else "generic-lfp"
        curves = ({"ac_to_dc_efficiency": "ac_to_dc_efficiency", "dc_to_ac_efficiency": "dc_to_ac_efficiency"}
                  if inverter else {"charging_efficiency": "charge_efficiency", "discharging_efficiency": "discharge_efficiency"})
        axis = "load_fraction" if inverter else "c_rate"
        for item in devices.get(collection, []):
            overrides = {field: item[field] for field in curves if item.get(field) is not None}
            if not overrides:
                continue
            source = item.get(key) or generic
            if not isinstance(source, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", source) or source == "schema":
                raise RuntimeError(f"Ungültiges EOS-Profil: {source!r}")
            doc = _plain_http_json(base_url, "GET", f"/v1/profile/{kind}/{source}")
            if not isinstance(doc, dict):
                raise RuntimeError(f"EOS-Profil {source} ist kein JSON-Dokument")
            doc = json.loads(json.dumps(doc))
            for field, value in overrides.items():
                try:
                    factor = float(value)
                except (TypeError, ValueError):
                    raise RuntimeError(f"Ungültiger Wirkungsgrad {field}: {value!r}")
                if inverter and field == "ac_to_dc_efficiency" and factor == 0:
                    # Legacy 0 disables AC charging; do not make an invalid zero curve.
                    item.setdefault("profile_adjustment", {})["max_ac_charge_power_w"] = 0
                    item["max_ac_charge_power_w"] = 0
                    continue
                if not 0 < factor <= 1:
                    raise RuntimeError(f"Ungültiger Wirkungsgrad {field}: {value!r}")
                curve = doc.get(curves[field])
                if not isinstance(curve, dict) or not isinstance(curve.get(axis), list) or len(curve[axis]) < 2:
                    raise RuntimeError(f"EOS-Profil {source}: unbekanntes Kurvenformat {curves[field]}")
                curve["efficiency"] = [factor] * len(curve[axis])
            # Keep source limit maps, thermal/SoC cutoffs and other parameters intact.
            digest = hashlib.sha256(json.dumps(doc, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:24]
            name = f"pv-manager-{kind}-{digest}"
            path = f"/v1/profile/{kind}/{name}"
            # Do not silently overwrite an existing profile, even a generated one.
            try:
                existing = _plain_http_json(base_url, "GET", path)
            except RuntimeError as exc:
                if not isinstance(exc.__cause__, urllib.error.HTTPError) or exc.__cause__.code != 404:
                    raise
                _plain_http_json(base_url, "PUT", path, doc)
                existing = _plain_http_json(base_url, "GET", path)
            if not eos_compat.matches(doc, existing):
                raise RuntimeError(f"EOS-Profil-Readback fehlgeschlagen: {name}")
            item[key] = name
            for field in overrides:
                item.pop(field, None)
            prepared.append(name)
    return prepared


def _expose_generated_profile_efficiencies(base_url: str, devices: dict[str, Any]) -> None:
    """Show actual constant values from our generated profiles, not reference-point values."""
    cache = {}
    for collection in EOS_SETUP_DEFAULTS:
        inverter = collection == "inverters"
        kind = "inverter" if inverter else "battery"
        key = "inverter_profile" if inverter else "battery_profile"
        curves = ({"ac_to_dc_efficiency": "ac_to_dc_efficiency", "dc_to_ac_efficiency": "dc_to_ac_efficiency"}
                  if inverter else {"charging_efficiency": "charge_efficiency", "discharging_efficiency": "discharge_efficiency"})
        for item in devices.get(collection, []):
            name = item.get(key)
            if not isinstance(name, str) or not re.fullmatch(r"pv-manager-" + kind + r"-[a-f0-9]{24}", name):
                continue
            if name not in cache:
                try:
                    cache[name] = _plain_http_json(base_url, "GET", f"/v1/profile/{kind}/{name}")
                except RuntimeError as exc:
                    cache[name] = None
                    item["_eos_profile_error"] = str(exc)
            doc = cache[name]
            if not isinstance(doc, dict):
                continue
            for field, curve_key in curves.items():
                curve = doc.get(curve_key)
                points = curve.get("efficiency") if isinstance(curve, dict) else None
                if isinstance(points, list) and points and all(eos_compat.matches(points[0], v) for v in points):
                    item.setdefault(field, points[0])
            if inverter and (item.get("profile_adjustment") or {}).get("max_ac_charge_power_w") == 0:
                item["ac_to_dc_efficiency"] = 0


def _eos_device_summary(devices: dict[str, Any]) -> dict[str, int]:
    return {
        collection: len(_eos_device_items(devices.get(collection)))
        for collection in EOS_DEVICE_COLLECTIONS
    }


def _saved_eos_template() -> dict[str, Any]:
    data = _json_load(EOS_SETUP_FILE, {})
    return data if isinstance(data, dict) else {}


def _eos_workspace() -> dict[str, Any]:
    pv_interface = _pv_manager_eos_interface()
    saved = _saved_eos_template()
    eos: dict[str, Any] = {"reachable": False, "config": {}, "devices": {}}
    try:
        base_url, health, config = _eos_connection()
        devices = config.get("devices") if isinstance(config.get("devices"), dict) else {}
        adapter = config.get("adapter") if isinstance(config.get("adapter"), dict) else {}
        schema = _eos_schema_info(base_url)
        eos = {
            "reachable": True,
            "base_url": base_url,
            "health": health,
            "version": ((config.get("general") or {}).get("version") if isinstance(config.get("general"), dict) else None) or schema.get("version"),
            "planning_api": {**planning_status(config), "native_run_supported": schema.get("native_run_supported", False)},
            "thermal_sources": _eos_device_items(devices.get("heat_sources")),
            "devices": _eos_devices_as_lists(devices),
            "summary": _eos_device_summary(devices),
            "adapter_provider": adapter.get("provider") or [],
            "pvforecast": (
                config.get("pvforecast")
                if isinstance(config.get("pvforecast"), dict)
                else {}
            ),
            "schema": schema,
            "adapter": {
                "homeassistant": {
                    key: value
                    for key, value in ((adapter.get("homeassistant") or {}).items() if isinstance(adapter.get("homeassistant"), dict) else [])
                    if key in EOS_HA_ADAPTER_FIELDS
                }
            },
        }
    except Exception as exc:
        eos["error"] = str(exc)

    if eos.get("reachable"):
        _expose_generated_profile_efficiencies(base_url, eos["devices"])

    payload = pv_interface.get("payload") if isinstance(pv_interface.get("payload"), dict) else {}
    pv_devices = payload.get("devices") if isinstance(payload.get("devices"), dict) else {}
    pv_devices = _fill_missing_pv_device_values(
        pv_devices,
        eos.get("devices") if isinstance(eos.get("devices"), dict) else {},
    )
    # Previously reviewed saved values are a fallback if live EOS has no value.
    pv_devices = _fill_missing_pv_device_values(pv_devices, saved.get("devices") or {})
    pv_devices = _prefill_eos_setup_defaults(pv_devices)
    pv_setup_block = {
        **pv_interface,
        "devices": pv_devices,
        "summary": _eos_device_summary(pv_devices),
        "bindings": payload.get("pv_manager_bindings") or {},
        "entity_bindings": payload.get("pv_manager_entity_bindings") or {},
        "capability_notes": payload.get("eos_capability_notes") or {},
        "thermal_candidates": (payload.get("pv_manager_flexible_consumers") or {}).get("heat_pumps", []),
        "forecast": (
            (payload.get("pv_manager_entity_bindings") or {}).get("forecast")
            if isinstance(payload.get("pv_manager_entity_bindings"), dict)
            else {}
        ) or {},
    }
    if eos.get("reachable"):
        eos["validation"] = _validate_eos_configuration(
            eos.get("devices"),
            current_config=(config if 'config' in locals() and isinstance(config, dict) else {}),
            schema=eos.get("schema") if isinstance(eos.get("schema"), dict) else {},
            pv_setup=pv_setup_block,
        )
    return {
        "eos": eos,
        "pv_setup": pv_setup_block,
        "saved": saved,
        "last_write": _json_load(EOS_LAST_WRITE_FILE, {}),
        "forecast_sync": _json_load(EOS_FORECAST_SYNC_FILE, {}),
    }



def _latest_eos_audit() -> dict[str, Any]:
    report = _json_load(EOS_AUDIT_LAST_FILE, {})
    if not isinstance(report, dict):
        return {}
    archive = str(report.get("archive") or "")
    if not re.fullmatch(r"eos-data-audit-\d{8}T\d{6}Z\.zip", archive):
        return {}
    if not (EOS_AUDIT_DIR / archive).is_file():
        return {}
    return report


def _run_eos_audit(days: int) -> dict[str, Any]:
    """An explicit, read-only scan. No EOS settings/measurements are written."""
    if not EOS_AUDIT_LOCK.acquire(blocking=False):
        raise RuntimeError("EOS-Daten-Audit läuft bereits; keine zweite Abfrage starten")
    try:
        base_url, _health, config = _eos_connection()
        result = create_audit(
            base_url, config, EOS_AUDIT_DIR,
            days=days, adapter_fields=tuple(EOS_HA_ADAPTER_FIELDS),
        )
        _atomic_json_write(EOS_AUDIT_LAST_FILE, result)
        return result
    finally:
        EOS_AUDIT_LOCK.release()


def _save_eos_template(data: dict[str, Any]) -> dict[str, Any]:
    devices = _clean_eos_devices(data.get("devices"))
    eos_version = None
    try:
        _base_url, _health, current = _eos_connection()
        if isinstance(current.get("general"), dict):
            eos_version = current["general"].get("version")
    except Exception:
        pass
    result = {
        "version": 2,
        "saved_at": datetime.now(timezone.utc).isoformat(),
        "eos_version": eos_version,
        "devices": devices,
        "summary": _eos_device_summary(devices),
    }
    EOS_SETUP_FILE.parent.mkdir(parents=True, exist_ok=True)
    EOS_SETUP_FILE.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


def _all_measurement_keys(config: dict[str, Any]) -> set[str]:
    result: set[str] = set()
    devices = config.get("devices") if isinstance(config.get("devices"), dict) else {}
    for collection in EOS_DEVICE_COLLECTIONS:
        for item in _eos_device_items(devices.get(collection)):
            if not isinstance(item, dict):
                continue
            for key, value in item.items():
                if str(key).startswith("measurement_key") and isinstance(value, str) and value:
                    result.add(value)
                elif str(key) == "measurement_keys" and isinstance(value, list):
                    result.update(str(x) for x in value if x)
    return result


def _remap_eos_config_bindings(
    mappings: Any, previous: dict[str, Any], configured: dict[str, Any],
    own_entities: set[str],
) -> dict[str, str]:
    """Preserve foreign dynamic config mappings across list -> stable-ID migration."""

    source = mappings if isinstance(mappings, dict) else {}
    old_devices = previous.get("devices") if isinstance(previous.get("devices"), dict) else {}
    new_devices = configured.get("devices") if isinstance(configured.get("devices"), dict) else {}
    output: dict[str, str] = {}
    for key_raw, entity_raw in source.items():
        key, entity = str(key_raw), str(entity_raw)
        if entity in own_entities:
            continue
        parts = key.split("/")
        if len(parts) >= 4 and parts[0] == "devices" and parts[1] in EOS_DEVICE_COLLECTIONS:
            collection = parts[1]
            old_items = _eos_device_items(old_devices.get(collection))
            new_items = _eos_device_items(new_devices.get(collection))
            new_ids = [str(item.get("device_id") or "") for item in new_items]
            old_selector = parts[2]
            if old_selector.isdecimal() and isinstance(old_devices.get(collection), list):
                index = int(old_selector)
                if index >= len(old_items):
                    continue
                device_id = str(old_items[index].get("device_id") or "")
            else:
                device_id = old_selector
            if not device_id or device_id.startswith("pv_manager_") or device_id not in new_ids:
                continue
            current_container = new_devices.get(collection)
            parts[2] = (device_id if isinstance(current_container, dict)
                        else str(new_ids.index(device_id)))
            target = next(x for x in new_items if str(x.get("device_id") or "") == device_id)
            field = eos_compat.binding_field(collection, "/".join(parts[3:]), target, ohmrakel=eos_compat.ohmrakel_config(configured))
            if field is None:
                continue
            key = "/".join(parts[:3] + [field])
        output[key] = entity
    return output


def _pv_entity_binding_index(pv_setup: dict[str, Any]) -> tuple[dict[str, dict[str, str]], set[str]]:
    raw = pv_setup.get("entity_bindings") if isinstance(pv_setup.get("entity_bindings"), dict) else {}
    index: dict[str, dict[str, str]] = {}
    own: set[str] = set()
    for collection in EOS_DEVICE_COLLECTIONS:
        for item in raw.get(collection, []) if isinstance(raw.get(collection), list) else []:
            if not isinstance(item, dict):
                continue
            eos_id = str(item.get("eos_device_id") or "")
            entities = item.get("entities") if isinstance(item.get("entities"), dict) else {}
            clean = {str(k): str(v) for k, v in entities.items() if v}
            if eos_id:
                index[eos_id] = clean
                own.update(clean.values())
    energy = raw.get("energy_counters") if isinstance(raw.get("energy_counters"), dict) else {}
    own.update(str(v) for v in energy.values() if v)
    return index, own


def _build_manual_adapter_patch(
    previous: dict[str, Any],
    configured: dict[str, Any],
    pv_setup: dict[str, Any],
) -> dict[str, Any]:
    adapter = previous.get("adapter") if isinstance(previous.get("adapter"), dict) else {}
    current_ha = adapter.get("homeassistant") if isinstance(adapter.get("homeassistant"), dict) else {}
    ha_input: dict[str, Any] = {
        key: current_ha.get(key)
        for key in EOS_HA_ADAPTER_FIELDS
        if key in current_ha and current_ha.get(key) is not None
    }
    entity_index, own_entities = _pv_entity_binding_index(pv_setup)
    raw_bindings = pv_setup.get("entity_bindings") if isinstance(pv_setup.get("entity_bindings"), dict) else {}
    energy = raw_bindings.get("energy_counters") if isinstance(raw_bindings.get("energy_counters"), dict) else {}
    normalized_emr = {
        "load_emr_entity_ids": energy.get("energy_house_load_total"),
        "grid_export_emr_entity_ids": energy.get("energy_grid_export_total"),
        "grid_import_emr_entity_ids": energy.get("energy_grid_import_total"),
        "pv_production_emr_entity_ids": energy.get("energy_pv_production_total"),
    }
    for field, entity_id in normalized_emr.items():
        if entity_id:
            ha_input[field] = [str(entity_id)]
    config_map = _remap_eos_config_bindings(
        ha_input.get("config_entity_ids") or {}, previous, configured, own_entities
    )
    valid_measurements = _all_measurement_keys(configured)
    measurement_map = {
        str(key): str(value)
        for key, value in (ha_input.get("device_measurement_entity_ids") or {}).items()
        if str(value) not in own_entities and str(key) in valid_measurements
    }

    devices = configured.get("devices") if isinstance(configured.get("devices"), dict) else {}
    batteries = devices.get("batteries")
    for index, item in enumerate(_eos_device_items(batteries)):
        selector = str(item.get("device_id") or "") if isinstance(batteries, dict) else str(index)
        if not isinstance(item, dict):
            continue
        eos_id = str(item.get("device_id") or "")
        entities = entity_index.get(eos_id)
        if not entities:
            continue
        for eos_field, sensor_field in (
            ("capacity_wh", "eos_capacity_wh"),
            ("max_charge_power_w", "eos_max_charge_power_w"),
            ("min_soc_percentage", "eos_min_soc_percentage"),
            ("max_soc_percentage", "eos_max_soc_percentage"),
        ):
            if entities.get(sensor_field):
                config_map[f"devices/batteries/{selector}/{eos_compat.binding_field('batteries', eos_field, item)}"] = entities[sensor_field]
        item = eos_compat.measurement_fields(item)
        if item.get("measurement_key_soc_factor") and entities.get("soc_factor"):
            measurement_map[str(item["measurement_key_soc_factor"])] = entities["soc_factor"]
        if item.get("measurement_key_power_3_phase_sym_w") and entities.get("battery_power_w"):
            measurement_map[str(item["measurement_key_power_3_phase_sym_w"])] = entities["battery_power_w"]

    inverters = devices.get("inverters")
    for index, item in enumerate(_eos_device_items(inverters)):
        selector = str(item.get("device_id") or "") if isinstance(inverters, dict) else str(index)
        if not isinstance(item, dict):
            continue
        eos_id = str(item.get("device_id") or "")
        entities = entity_index.get(eos_id)
        # For native multi-inverter systems, preserve the reviewed individual
        # nameplate values rather than overwriting them with a split site limit.
        if entities and entities.get("eos_max_power_w") and not (eos_compat.ohmrakel_config(configured) and len(_eos_device_items(inverters)) > 1):
            config_map[f"devices/inverters/{selector}/{eos_compat.binding_field('inverters', 'max_power_w', item)}"] = entities["eos_max_power_w"]

    electric_vehicles = devices.get("electric_vehicles")
    for index, item in enumerate(_eos_device_items(electric_vehicles)):
        selector = str(item.get("device_id") or "") if isinstance(electric_vehicles, dict) else str(index)
        if not isinstance(item, dict):
            continue
        eos_id = str(item.get("device_id") or "")
        entities = entity_index.get(eos_id)
        if not entities:
            continue
        for eos_field, sensor_field in (
            ("capacity_wh", "eos_capacity_wh"),
            ("max_charge_power_w", "eos_max_charge_power_w"),
            ("min_charge_power_w", "eos_min_charge_power_w"),
            ("min_soc_percentage", "eos_min_soc_percentage"),
            ("max_soc_percentage", "eos_max_soc_percentage"),
        ):
            if entities.get(sensor_field):
                config_map[f"devices/electric_vehicles/{selector}/{eos_compat.binding_field('electric_vehicles', eos_field, item)}"] = entities[sensor_field]
        item = eos_compat.measurement_fields(item)
        if item.get("measurement_key_soc_factor") and entities.get("eos_soc_factor"):
            measurement_map[str(item["measurement_key_soc_factor"])] = entities["eos_soc_factor"]
        if item.get("measurement_key_power_3_phase_sym_w") and entities.get("eos_power_w"):
            measurement_map[str(item["measurement_key_power_3_phase_sym_w"])] = entities["eos_power_w"]

    ha_input["config_entity_ids"] = config_map
    ha_input["device_measurement_entity_ids"] = measurement_map

    previous_devices = previous.get("devices") if isinstance(previous.get("devices"), dict) else {}
    previous_ids = {
        str(item.get("device_id"))
        for collection in EOS_DEVICE_COLLECTIONS
        for item in _eos_device_items(previous_devices.get(collection))
        if isinstance(item, dict) and item.get("device_id")
    }
    configured_ids = {
        str(item.get("device_id"))
        for collection in EOS_DEVICE_COLLECTIONS
        for item in _eos_device_items(devices.get(collection))
        if isinstance(item, dict) and item.get("device_id")
    }
    removed_ids = previous_ids - configured_ids
    if removed_ids:
        instructions = ha_input.get("device_instruction_entity_ids")
        if isinstance(instructions, list):
            ha_input["device_instruction_entity_ids"] = [
                str(entity) for entity in instructions
                if not any(str(entity) == f"sensor.eos_{device_id}" for device_id in removed_ids)
            ]
        solutions = ha_input.get("solution_entity_ids")
        if isinstance(solutions, list):
            ha_input["solution_entity_ids"] = [
                str(entity) for entity in solutions
                if not any(str(entity).startswith(f"sensor.eos_{device_id}_") for device_id in removed_ids)
            ]

    providers = [str(x) for x in (adapter.get("provider") or []) if x]
    if not any(x.casefold() == "homeassistant" for x in providers):
        providers.append("HomeAssistant")
    return {"provider": providers or ["HomeAssistant"], "homeassistant": eos_compat.clean_bindings(ha_input)}


def _put_eos_devices_exact(
    base_url: str, devices: dict[str, Any], *,
    schema: dict[str, Any] | None = None,
    current: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Replace EOS devices with the native shape (ID map in new EOS 0.3)."""

    resolved_schema = schema if schema is not None else _eos_schema_info(base_url)
    configured: dict[str, Any] = {}
    for collection in EOS_DEVICE_COLLECTIONS:
        items = _eos_device_items(devices.get(collection))
        shape = _eos_device_format(collection, schema=resolved_schema, current=current)
        field_info = ((resolved_schema or {}).get("collections") or {}).get(collection) or {}
        profiled = eos_compat.uses_profiles(collection, current, field_info.get("fields"))
        items = [eos_compat.native(collection, item, profiled or eos_compat.profile_device(item), ohmrakel=eos_compat.ohmrakel_config(current)) for item in items]
        value = (
            {str(item["device_id"]): item for item in items}
            if shape == "map" else items
        )
        configured = _plain_http_json(
            base_url, "PUT", f"/v1/config/devices/{collection}", value
        )
        if not isinstance(configured, dict):
            raise RuntimeError(f"EOS lieferte für devices/{collection} keine Konfiguration zurück")
        configured = _plain_http_json(
            base_url, "PUT", f"/v1/config/devices/max_{collection}", len(items)
        )
        if not isinstance(configured, dict):
            raise RuntimeError(f"EOS lieferte für max_{collection} keine Konfiguration zurück")
    return configured


def _put_eos_adapter_exact(base_url: str, adapter_input: dict[str, Any]) -> dict[str, Any]:
    """Write only the adapter paths owned by PV Manager via nested config PUTs."""

    configured: dict[str, Any] = {}
    providers = [str(x) for x in (adapter_input.get("provider") or []) if x]
    configured = _plain_http_json(base_url, "PUT", "/v1/config/adapter/provider", providers)
    ha = adapter_input.get("homeassistant") if isinstance(adapter_input.get("homeassistant"), dict) else {}
    configured = _plain_http_json(base_url, "PUT", "/v1/config/adapter/homeassistant", ha)
    if not isinstance(configured, dict):
        raise RuntimeError("EOS lieferte beim Schreiben des Home-Assistant-Adapters keine Konfiguration zurück")
    return configured


def _rollback_eos_configuration(base_url: str, previous: dict[str, Any]) -> None:
    """Best-effort rollback of device and writable adapter settings."""

    previous_devices = _clean_eos_devices(previous.get("devices"))
    adapter = previous.get("adapter") if isinstance(previous.get("adapter"), dict) else {}
    current_ha = adapter.get("homeassistant") if isinstance(adapter.get("homeassistant"), dict) else {}
    adapter_input = {
        "provider": [str(x) for x in (adapter.get("provider") or []) if x],
        "homeassistant": {
            key: current_ha.get(key)
            for key in EOS_HA_ADAPTER_FIELDS
            if key in current_ha and current_ha.get(key) is not None
        },
    }
    _put_eos_devices_exact(base_url, previous_devices, current=previous)
    _put_eos_adapter_exact(base_url, adapter_input)
    previous_pvforecast = previous.get("pvforecast") if isinstance(previous.get("pvforecast"), dict) else {}
    if previous_pvforecast.get("provider"):
        _plain_http_json(
            base_url,
            "PUT",
            "/v1/config/pvforecast/provider",
            previous_pvforecast.get("provider"),
        )
    _plain_http_json(base_url, "PUT", "/v1/config/file", None)


def _eos_value_matches(expected: Any, actual: Any) -> bool:
    """Compare explicit EOS settings while tolerating numeric JSON normalization."""

    if isinstance(expected, bool) or isinstance(actual, bool):
        return expected is actual
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        return abs(float(expected) - float(actual)) <= max(1e-9, abs(float(expected)) * 1e-9)
    if isinstance(expected, list) and isinstance(actual, list):
        return len(expected) == len(actual) and all(
            _eos_value_matches(left, right) for left, right in zip(expected, actual)
        )
    return expected == actual


def _verify_eos_device_write(
    requested_devices: dict[str, Any],
    configured: dict[str, Any],
) -> list[str]:
    """Verify that EOS actually kept the staged device list and explicit values."""

    errors: list[str] = []
    actual_devices = configured.get("devices") if isinstance(configured.get("devices"), dict) else {}
    for collection in EOS_DEVICE_COLLECTIONS:
        requested_list = _eos_device_items(requested_devices.get(collection))
        actual_list = _eos_device_items(actual_devices.get(collection))
        expected_max = len(requested_list)
        actual_max = actual_devices.get(f"max_{collection}")
        if actual_max != expected_max:
            errors.append(
                f"max_{collection}: EOS meldet {actual_max!r} statt {expected_max}; "
                "dadurch könnten Default-Geräte aktiv bleiben"
            )
        requested_by_id = {
            str(item.get("device_id")): item
            for item in requested_list
            if isinstance(item, dict) and item.get("device_id")
        }
        actual_by_id = {
            str(item.get("device_id")): item
            for item in actual_list
            if isinstance(item, dict) and item.get("device_id")
        }
        if set(requested_by_id) != set(actual_by_id):
            missing = sorted(set(requested_by_id) - set(actual_by_id))
            unexpected = sorted(set(actual_by_id) - set(requested_by_id))
            if missing:
                errors.append(f"{collection}: nach EOS-Schreiben fehlen {', '.join(missing[:6])}")
            if unexpected:
                errors.append(f"{collection}: EOS enthält weiterhin unerwartet {', '.join(unexpected[:6])}")
        for device_id, requested in requested_by_id.items():
            actual = actual_by_id.get(device_id)
            if not isinstance(actual, dict):
                continue
            if eos_compat.profile_device(actual):
                effective_key = "effective_nominal_power_w" if collection == "inverters" else "effective_nominal_capacity_wh"
                if effective_key in actual and not actual[effective_key]:
                    errors.append(f"{collection}/{device_id}/{effective_key}: EOS-Profil nicht aufgelöst")
            explicit = eos_compat.native(collection, requested, eos_compat.profile_device(actual), ohmrakel=eos_compat.ohmrakel_config(configured))
            for key, expected in explicit.items():
                if key == "device_id":
                    continue
                if key not in actual:
                    errors.append(f"{collection}/{device_id}/{key}: fehlt nach dem Schreiben")
                    continue
                if not eos_compat.matches(expected, actual.get(key)):
                    errors.append(
                        f"{collection}/{device_id}/{key}: EOS meldet {actual.get(key)!r} statt {expected!r}"
                    )
    return errors


def _verify_eos_adapter_write(
    expected_adapter: dict[str, Any],
    configured: dict[str, Any],
) -> list[str]:
    """Verify the PV-Manager-owned Home Assistant bindings after an EOS write."""

    errors: list[str] = []
    expected_ha = expected_adapter.get("homeassistant") if isinstance(expected_adapter.get("homeassistant"), dict) else {}
    adapter = configured.get("adapter") if isinstance(configured.get("adapter"), dict) else {}
    actual_ha = adapter.get("homeassistant") if isinstance(adapter.get("homeassistant"), dict) else {}

    for field in (
        "load_emr_entity_ids",
        "grid_export_emr_entity_ids",
        "grid_import_emr_entity_ids",
        "pv_production_emr_entity_ids",
    ):
        expected = expected_ha.get(field)
        if expected is None:
            continue
        actual = actual_ha.get(field)
        if isinstance(expected, list) and isinstance(actual, list):
            if [str(x) for x in actual] != [str(x) for x in expected]:
                errors.append(f"adapter/homeassistant/{field}: EOS hat die Bindung nicht übernommen")
        elif actual != expected:
            errors.append(f"adapter/homeassistant/{field}: EOS hat die Bindung nicht übernommen")

    for field in ("config_entity_ids", "device_measurement_entity_ids"):
        expected = expected_ha.get(field) if isinstance(expected_ha.get(field), dict) else {}
        actual = actual_ha.get(field) if isinstance(actual_ha.get(field), dict) else {}
        for key, value in expected.items():
            if str(actual.get(key) or "") != str(value):
                errors.append(f"adapter/homeassistant/{field}/{key}: EOS-Bindung fehlt nach dem Schreiben")
    return errors


def _direct_eos_config_value(
    devices: dict[str, Any], path: str,
) -> tuple[bool, Any]:
    """Resolve a staged value from an EOS stable-ID or legacy-index config path."""

    parts = str(path).split("/")
    if len(parts) < 4 or parts[0] != "devices" or parts[1] not in EOS_DEVICE_COLLECTIONS:
        return False, None
    items = _eos_device_items(devices.get(parts[1]))
    if parts[2].isdecimal() and isinstance(devices.get(parts[1]), list):
        index = int(parts[2])
        item = items[index] if 0 <= index < len(items) else None
    else:
        item = next((x for x in items if str(x.get("device_id") or "") == parts[2]), None)
    if not isinstance(item, dict):
        return False, None
    if len(parts) > 4:
        item = eos_compat.native(parts[1], item, True)
    value = item
    for part in parts[3:]:
        if not isinstance(value, dict) or part not in value:
            return False, None
        value = value[part]
    return True, value


def _config_binding_problem(path: str, state: Any) -> str | None:
    """Describe why a dynamic EOS config source is unsafe to use."""

    if not isinstance(state, dict):
        return "Home-Assistant-Entität fehlt"
    raw = state.get("state")
    try:
        numeric = float(raw)
    except (TypeError, ValueError):
        return f"kein numerischer Wert ({raw!r})"
    if numeric != numeric or numeric in (float("inf"), float("-inf")):
        return "ungültiger Zahlenwert"

    attrs = state.get("attributes") if isinstance(state.get("attributes"), dict) else {}
    unit = str(attrs.get("unit_of_measurement") or "")
    field = str(path).rsplit("/", 1)[-1]
    expected_unit = (
        "Wh"
        if field in ("capacity_wh", "nominal_capacity_wh")
        else "W"
        if field.endswith("_power_w")
        else "%"
        if field.endswith("_soc_percentage")
        else None
    )
    if expected_unit is not None and unit != expected_unit:
        return f"Einheit {unit!r} statt {expected_unit!r}"
    return None


def _verify_live_entity_values(
    adapter_patch: dict[str, Any],
    direct_devices: dict[str, Any] | None = None,
) -> tuple[list[str], list[str]]:
    """Verify live measurements and safely fall back to staged static ratings.

    Capacity and power limits are configuration values, not measurements.  If a
    derived PV-Manager config sensor is temporarily unavailable (or the provider
    cannot expose the value at all), EOS must keep the explicit reviewed value
    from the device draft instead of replacing it with ``unknown``.  SoC and
    power measurements as well as the four energy counters remain mandatory.
    """

    try:
        states = _core_request("states", timeout=20)
    except Exception as exc:
        return [f"Home-Assistant-Livewerte konnten nicht gelesen werden: {exc}"], []
    state_index = {
        str(item.get("entity_id")): item
        for item in states
        if isinstance(item, dict) and item.get("entity_id")
    } if isinstance(states, list) else {}
    ha = adapter_patch.get("homeassistant") if isinstance(adapter_patch.get("homeassistant"), dict) else {}
    errors: list[str] = []
    static_fallbacks: list[str] = []

    config_values = ha.get("config_entity_ids") if isinstance(ha.get("config_entity_ids"), dict) else {}
    for path, entity_id in list(config_values.items()):
        entity_id = str(entity_id)
        if not entity_id.startswith("sensor.pv_manager_"):
            continue
        problem = _config_binding_problem(str(path), state_index.get(entity_id))
        if problem is None:
            continue
        has_direct, direct_value = _direct_eos_config_value(
            direct_devices or {}, str(path)
        )
        try:
            direct_numeric = float(direct_value)
            direct_valid = (
                has_direct
                and direct_numeric == direct_numeric
                and direct_numeric not in (float("inf"), float("-inf"))
            )
        except (TypeError, ValueError):
            direct_valid = False
        if direct_valid:
            del config_values[path]
            static_fallbacks.append(
                f"{path}: direkter Entwurfswert {direct_value!r}; "
                f"{entity_id} wurde nicht gebunden ({problem})"
            )
        else:
            errors.append(f"config_entity_ids/{path}: {entity_id} hat {problem}")

    expected: dict[str, str] = {}
    for field in (
        "load_emr_entity_ids",
        "grid_export_emr_entity_ids",
        "grid_import_emr_entity_ids",
        "pv_production_emr_entity_ids",
    ):
        for entity_id in ha.get(field, []) if isinstance(ha.get(field), list) else []:
            expected[str(entity_id)] = field
    values = ha.get("device_measurement_entity_ids") if isinstance(ha.get("device_measurement_entity_ids"), dict) else {}
    for key, entity_id in values.items():
        if str(entity_id).startswith("sensor.pv_manager_"):
            expected[str(entity_id)] = f"device_measurement_entity_ids/{key}"

    energy_fields = {
        "load_emr_entity_ids",
        "grid_export_emr_entity_ids",
        "grid_import_emr_entity_ids",
        "pv_production_emr_entity_ids",
    }
    for entity_id, field in sorted(expected.items()):
        state = state_index.get(entity_id)
        if not isinstance(state, dict):
            errors.append(f"{field}: Home-Assistant-Entität {entity_id} fehlt")
            continue
        raw = state.get("state")
        try:
            numeric = float(raw)
        except (TypeError, ValueError):
            errors.append(f"{field}: {entity_id} hat keinen numerischen Wert ({raw!r})")
            continue
        if numeric != numeric or numeric in (float("inf"), float("-inf")):
            errors.append(f"{field}: {entity_id} hat einen ungültigen Zahlenwert")
        attrs = state.get("attributes") if isinstance(state.get("attributes"), dict) else {}
        if field in energy_fields and str(attrs.get("unit_of_measurement") or "") not in {"Wh", "kWh"}:
            errors.append(
                f"{field}: {entity_id} muss Wh oder kWh liefern, meldet aber "
                f"{attrs.get('unit_of_measurement')!r}"
            )
        if "soc-factor" in field and not 0.0 <= numeric <= 1.0:
            errors.append(f"{field}: SoC-Faktor {numeric} liegt nicht zwischen 0 und 1")
    return errors, static_fallbacks


def _query_home_assistant_solcast() -> tuple[dict[str, Any], dict[str, Any]]:
    """Read the combined cached Solcast forecast through its HA action."""

    now = datetime.now(timezone.utc)
    start, end = solcast_query_window(now)
    response = _core_request(
        "services/solcast_solar/query_forecast_data?return_response",
        "POST",
        {
            "start_date_time": start.isoformat(),
            "end_date_time": end.isoformat(),
            "undampened": False,
        },
        timeout=45,
    )
    return build_eos_pvforecast_import(response)


def _configure_and_import_solcast(
    base_url: str,
    pv_setup: dict[str, Any],
) -> dict[str, Any]:
    forecast = pv_setup.get("forecast") if isinstance(pv_setup.get("forecast"), dict) else {}
    if str(forecast.get("profile") or "") != "solcast":
        return {"enabled": False, "profile": str(forecast.get("profile") or "none")}
    configured = _plain_http_json(
        base_url,
        "PUT",
        "/v1/config/pvforecast/provider",
        "PVForecastImport",
    )
    provider = str((configured.get("pvforecast") or {}).get("provider") or "")
    if provider.casefold() != "pvforecastimport":
        raise RuntimeError(
            f"EOS hat pvforecast.provider nicht übernommen (Read-back: {provider!r})"
        )
    import_payload, stats = _query_home_assistant_solcast()
    control_hours = genetic_control_hours(configured)
    validate_forecast_window(import_payload, datetime.now(timezone.utc), hours=control_hours)
    imported = _plain_http_json(
        base_url,
        "PUT",
        "/v1/prediction/import/PVForecastImport",
        import_payload,
        timeout=30,
    )
    if imported is not None and not isinstance(imported, dict):
        raise RuntimeError("EOS lieferte nach dem Solcast-Import eine ungültige Antwort")
    series = _plain_http_json(
        base_url,
        "GET",
        "/v1/prediction/series?key=pvforecast_ac_power",
        None,
        timeout=20,
    )
    numeric_values = extract_eos_series_values(series, "pvforecast_ac_power")
    coverage = eos_forecast_coverage(series, import_payload, datetime.now(timezone.utc), hours=control_hours)
    if not coverage["control_complete"]:
        raise RuntimeError(
            "EOS-Solcast-Steuerhorizont unvollständig: "
            f"{coverage['control_matched']}/{coverage['control_expected']} Werte gültig. "
            f"Fehlend: {coverage['control_missing']}; "
            f"abweichend: {coverage['control_changed']}"
        )
    return {
        "enabled": True,
        "provider": "PVForecastImport",
        **stats,
        "control_horizon": coverage,
        "verified_numeric_values": len(numeric_values),
        "verified_minimum_w": min(numeric_values),
        "verified_maximum_w": max(numeric_values),
    }


def _sync_eos_solcast_forecast() -> dict[str, Any]:
    """Synchronize Solcast independently of the EOS device writer."""

    started_at = datetime.now(timezone.utc).isoformat()
    journal: dict[str, Any] = {
        "started_at": started_at,
        "stage": "connect",
        "ok": False,
    }
    EOS_FORECAST_SYNC_FILE.parent.mkdir(parents=True, exist_ok=True)
    EOS_FORECAST_SYNC_FILE.write_text(
        json.dumps(journal, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    try:
        base_url, _health, _config = _eos_connection()
        journal["base_url"] = base_url
        interface = _pv_manager_eos_interface()
        payload = interface.get("payload") if isinstance(interface.get("payload"), dict) else {}
        bindings = (
            payload.get("pv_manager_entity_bindings")
            if isinstance(payload.get("pv_manager_entity_bindings"), dict)
            else {}
        )
        forecast = bindings.get("forecast") if isinstance(bindings.get("forecast"), dict) else {}
        if str(forecast.get("profile") or "") != "solcast":
            raise RuntimeError(
                "Im aktiven PV-Manager-Setup ist Solcast nicht als Prognoseprofil ausgewählt"
            )
        journal["stage"] = "import_solcast_forecast"
        result = _configure_and_import_solcast(base_url, {"forecast": forecast})
        journal["forecast"] = result
        journal["stage"] = "save_provider"
        _plain_http_json(base_url, "PUT", "/v1/config/file", None)
        journal.update(
            {
                "ok": True,
                "stage": "verified",
                "finished_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        EOS_FORECAST_SYNC_FILE.write_text(
            json.dumps(journal, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        return journal
    except Exception as exc:
        journal.update(
            {
                "failed_stage": journal.get("stage"),
                "stage": "failed",
                "error": str(exc),
                "finished_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        EOS_FORECAST_SYNC_FILE.write_text(
            json.dumps(journal, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        raise RuntimeError(
            f"Solcast-Übertragung fehlgeschlagen: {exc}. Diagnose: {EOS_FORECAST_SYNC_FILE}"
        ) from exc


def _write_eos_configuration(data: dict[str, Any]) -> dict[str, Any]:
    """Explicitly write a reviewed EOS draft, with atomic final PUT and read-back.

    EOS 0.3 treats omitted SettingsEOS fields as falling back to other config
    sources. Therefore a second PUT containing only ``adapter`` can silently
    restore the old ``devices`` from the configuration file. We deliberately
    send devices + adapter together in the final PUT and verify the persisted
    result before reporting success.
    """

    base_url, _health, previous = _eos_connection()
    requested_devices = _clean_eos_devices(data.get("devices"))
    workspace = _eos_workspace()
    pv_setup = workspace.get("pv_setup", {}) if isinstance(workspace, dict) else {}
    pv_setup = pv_setup if isinstance(pv_setup, dict) else {}
    schema = _eos_schema_info(base_url)
    validation = _validate_eos_configuration(
        requested_devices,
        current_config=previous,
        schema=schema,
        pv_setup=pv_setup,
    )
    if validation["errors"]:
        raise RuntimeError(
            "EOS-Entwurf enthält Fehler: "
            + "; ".join(str(item.get("message")) for item in validation["errors"][:8])
        )

    EOS_BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = EOS_BACKUP_DIR / f"EOS.config.before-{stamp}.json"
    backup.write_text(json.dumps(previous, indent=2, ensure_ascii=False), encoding="utf-8")

    journal: dict[str, Any] = {
        "started_at": datetime.now(timezone.utc).isoformat(),
        "base_url": base_url,
        "backup": str(backup),
        "requested_summary": _eos_device_summary(requested_devices),
        "stage": "validated",
        "ok": False,
    }
    EOS_LAST_WRITE_FILE.write_text(json.dumps(journal, indent=2, ensure_ascii=False), encoding="utf-8")

    try:
        journal["stage"] = "prepare_efficiency_profiles"
        journal["efficiency_profiles"] = _prepare_eos_efficiency_profiles(
            base_url, requested_devices, schema, previous
        )
        # First stage the device list so EOS generates its read-only measurement
        # keys. This runtime change is *not* saved to file yet.
        journal["stage"] = "stage_devices"
        staged = _put_eos_devices_exact(
            base_url, requested_devices, schema=schema, current=previous
        )
        if not isinstance(staged, dict):
            raise RuntimeError("EOS akzeptierte die Gerätekonfiguration nicht vollständig")
        stage_errors = _verify_eos_device_write(requested_devices, staged)
        if stage_errors:
            raise RuntimeError("EOS-Geräte-Readback nach Staging fehlerhaft: " + "; ".join(stage_errors[:8]))

        entity_index, _own_entities = _pv_entity_binding_index(pv_setup)
        staged_managed = {
            str(item.get("device_id"))
            for collection in EOS_DEVICE_COLLECTIONS
            for item in (
                _eos_device_items(staged.get("devices", {}).get(collection))
                if isinstance(staged.get("devices"), dict) else []
            )
            if isinstance(item, dict)
            and str(item.get("device_id") or "").startswith("pv_manager_")
        }
        binding_required = {
            device_id
            for device_id in staged_managed
            if not device_id.startswith("pv_manager_appliance_")
        }
        missing_bindings = sorted(
            device_id for device_id in binding_required if device_id not in entity_index
        )
        if missing_bindings:
            raise RuntimeError(
                "PV-Manager-Geräte können noch nicht an entkoppelte HA-Entitäten gebunden werden: "
                + ", ".join(missing_bindings[:8])
                + ". Home Assistant/PV Manager nach dem Update einmal neu starten und EOS-Dialog erneut öffnen."
            )

        adapter_patch = _build_manual_adapter_patch(previous, staged, pv_setup)
        live_errors, static_config_fallbacks = _verify_live_entity_values(
            adapter_patch, requested_devices
        )
        journal["static_config_fallbacks"] = static_config_fallbacks
        if live_errors:
            raise RuntimeError(
                "PV-Manager-Daten für EOS sind unvollständig oder ungültig: "
                + "; ".join(live_errors[:12])
            )

        # EOS 0.3 root PUT merges with file/env/default sources.  Use the nested
        # config endpoints instead: device lists are replaced exactly, and the
        # adapter can no longer resurrect the old file-backed device lists.
        journal["stage"] = "write_devices_and_adapter"
        configured = _put_eos_devices_exact(
            base_url, requested_devices, schema=schema, current=previous
        )
        configured = _put_eos_adapter_exact(base_url, adapter_patch)
        if not isinstance(configured, dict):
            raise RuntimeError("EOS lieferte nach dem kombinierten Schreiben keine Konfiguration zurück")
        final_errors = _verify_eos_device_write(requested_devices, configured)
        final_errors.extend(_verify_eos_adapter_write(adapter_patch, configured))
        if final_errors:
            raise RuntimeError("EOS-Readback nach Schreiben fehlerhaft: " + "; ".join(final_errors[:8]))

        journal["stage"] = "import_solcast_forecast"
        forecast_result = _configure_and_import_solcast(base_url, pv_setup)
        journal["forecast"] = forecast_result
        EOS_FORECAST_SYNC_FILE.write_text(
            json.dumps(
                {
                    "started_at": journal["started_at"],
                    "finished_at": datetime.now(timezone.utc).isoformat(),
                    "base_url": base_url,
                    "stage": "verified",
                    "ok": True,
                    "forecast": forecast_result,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        journal["stage"] = "save_file"
        saved = _plain_http_json(base_url, "PUT", "/v1/config/file", None)
        if saved and not isinstance(saved, dict):
            raise RuntimeError("EOS lieferte beim Speichern der Konfigurationsdatei eine ungültige Antwort")

        # Read back *after* saving. Success is only shown if the file-backed EOS
        # configuration still contains the reviewed draft and adapter bindings.
        journal["stage"] = "verify_persisted"
        persisted = _plain_http_json(base_url, "GET", "/v1/config", None)
        if not isinstance(persisted, dict):
            raise RuntimeError("EOS-Konfiguration konnte nach dem Speichern nicht zurückgelesen werden")
        persisted_errors = _verify_eos_device_write(requested_devices, persisted)
        persisted_errors.extend(_verify_eos_adapter_write(adapter_patch, persisted))
        if forecast_result.get("enabled"):
            persisted_provider = str((persisted.get("pvforecast") or {}).get("provider") or "")
            if persisted_provider.casefold() != "pvforecastimport":
                persisted_errors.append(
                    "pvforecast/provider: EOS hat PVForecastImport nach dem Speichern nicht beibehalten"
                )
        if persisted_errors:
            raise RuntimeError(
                "EOS hat den Entwurf nach dem Dateispeichern nicht beibehalten: "
                + "; ".join(persisted_errors[:8])
            )
        configured = persisted
    except Exception as exc:
        failed_stage = str(journal.get("stage") or "unknown")
        journal["failed_stage"] = failed_stage
        journal["failed_at"] = datetime.now(timezone.utc).isoformat()
        journal["error"] = str(exc)
        rollback_error: str | None = None
        try:
            journal["stage"] = "rollback"
            _rollback_eos_configuration(base_url, previous)
        except Exception as rollback_exc:
            rollback_error = str(rollback_exc)
            journal["rollback_error"] = rollback_error
        EOS_LAST_WRITE_FILE.write_text(json.dumps(journal, indent=2, ensure_ascii=False), encoding="utf-8")
        if rollback_error:
            raise RuntimeError(
                f"EOS-Schreiben fehlgeschlagen ({exc}) und automatischer Rollback schlug ebenfalls fehl: "
                f"{rollback_error}. Backup: {backup}. Diagnose: {EOS_LAST_WRITE_FILE}"
            ) from exc
        raise RuntimeError(
            f"EOS-Schreiben fehlgeschlagen in Schritt '{failed_stage}': {exc}. "
            f"Der vorherige EOS-Stand wurde wiederhergestellt. Diagnose: {EOS_LAST_WRITE_FILE}"
        ) from exc

    result = {
        "written_at": datetime.now(timezone.utc).isoformat(),
        "base_url": base_url,
        "backup": str(backup),
        "diagnostic": str(EOS_LAST_WRITE_FILE),
        "validation": validation,
        "forecast": forecast_result,
        "static_config_fallbacks": journal.get("static_config_fallbacks", []),
        "config": configured,
        "devices": (
            configured.get("devices")
            if isinstance(configured, dict) and isinstance(configured.get("devices"), dict)
            else requested_devices
        ),
    }
    result["summary"] = _eos_device_summary(result["devices"])
    journal.update(
        {
            "ok": True,
            "stage": "verified",
            "written_at": result["written_at"],
            "persisted_summary": result["summary"],
        }
    )
    EOS_LAST_WRITE_FILE.write_text(json.dumps(journal, indent=2, ensure_ascii=False), encoding="utf-8")
    _save_state({"eos_manual_write": {k: v for k, v in result.items() if k != "config"}})
    return result

def _ws_send_frame(sock: socket.socket, payload: bytes, opcode: int = 0x1) -> None:
    """Send a masked WebSocket frame (client -> server)."""
    first = 0x80 | (opcode & 0x0F)
    length = len(payload)
    if length < 126:
        header = bytes([first, 0x80 | length])
    elif length < 65536:
        header = bytes([first, 0x80 | 126]) + struct.pack("!H", length)
    else:
        header = bytes([first, 0x80 | 127]) + struct.pack("!Q", length)
    mask = secrets.token_bytes(4)
    masked = bytes(byte ^ mask[i % 4] for i, byte in enumerate(payload))
    sock.sendall(header + mask + masked)


def _ws_recv_exact(sock: socket.socket, count: int) -> bytes:
    chunks: list[bytes] = []
    remaining = count
    while remaining:
        chunk = sock.recv(remaining)
        if not chunk:
            raise RuntimeError("Home-Assistant-WebSocket wurde unerwartet geschlossen")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def _ws_recv_message(sock: socket.socket) -> dict[str, Any]:
    """Receive one complete JSON message from the Home Assistant WebSocket."""
    fragments: list[bytes] = []
    message_opcode: int | None = None
    while True:
        head = _ws_recv_exact(sock, 2)
        b1, b2 = head[0], head[1]
        fin = bool(b1 & 0x80)
        opcode = b1 & 0x0F
        masked = bool(b2 & 0x80)
        length = b2 & 0x7F
        if length == 126:
            length = struct.unpack("!H", _ws_recv_exact(sock, 2))[0]
        elif length == 127:
            length = struct.unpack("!Q", _ws_recv_exact(sock, 8))[0]
        mask = _ws_recv_exact(sock, 4) if masked else b""
        payload = _ws_recv_exact(sock, length) if length else b""
        if masked:
            payload = bytes(byte ^ mask[i % 4] for i, byte in enumerate(payload))
        if opcode == 0x8:
            raise RuntimeError("Home-Assistant-WebSocket hat die Verbindung geschlossen")
        if opcode == 0x9:
            _ws_send_frame(sock, payload, 0xA)
            continue
        if opcode == 0xA:
            continue
        if opcode in (0x1, 0x2):
            message_opcode = opcode
            fragments = [payload]
        elif opcode == 0x0 and message_opcode is not None:
            fragments.append(payload)
        else:
            continue
        if not fin:
            continue
        if message_opcode != 0x1:
            raise RuntimeError("Unerwartete binäre WebSocket-Antwort von Home Assistant")
        try:
            return json.loads(b"".join(fragments).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeError("Ungültige WebSocket-Antwort von Home Assistant") from exc


def _ha_ws_registry_snapshot(timeout: float = 20.0) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Read HA device/entity registries through the supported WebSocket API.

    Direct .storage access is retained only as a fallback for older systems.
    """
    if not TOKEN:
        raise RuntimeError("SUPERVISOR_TOKEN fehlt")
    sock = socket.create_connection(("supervisor", 80), timeout=timeout)
    sock.settimeout(timeout)
    try:
        key = base64.b64encode(secrets.token_bytes(16)).decode("ascii")
        request = (
            "GET /core/websocket HTTP/1.1\r\n"
            "Host: supervisor\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n"
            f"Authorization: Bearer {TOKEN}\r\n"
            "\r\n"
        ).encode("ascii")
        sock.sendall(request)
        response = b""
        # Read byte-wise until the HTTP header terminator so a fast server cannot
        # place the first WebSocket frame in the same recv() buffer and make us
        # accidentally discard auth_required. This runs only once per scan.
        while b"\r\n\r\n" not in response and len(response) < 65536:
            chunk = sock.recv(1)
            if not chunk:
                break
            response += chunk
        header, sep, _ = response.partition(b"\r\n\r\n")
        if not sep or b" 101 " not in header.split(b"\r\n", 1)[0]:
            raise RuntimeError(f"WebSocket-Handshake fehlgeschlagen: {header[:200]!r}")
        hello = _ws_recv_message(sock)
        if hello.get("type") != "auth_required":
            raise RuntimeError(f"Unerwartete WebSocket-Begrüßung: {hello.get('type')}")
        _ws_send_frame(sock, json.dumps({"type": "auth", "access_token": TOKEN}).encode("utf-8"))
        auth = _ws_recv_message(sock)
        if auth.get("type") != "auth_ok":
            raise RuntimeError(f"WebSocket-Authentifizierung fehlgeschlagen: {auth}")

        commands = {
            1: "config/device_registry/list",
            2: "config/entity_registry/list",
        }
        for msg_id, msg_type in commands.items():
            _ws_send_frame(sock, json.dumps({"id": msg_id, "type": msg_type}).encode("utf-8"))
        results: dict[int, Any] = {}
        while len(results) < len(commands):
            msg = _ws_recv_message(sock)
            msg_id = msg.get("id")
            if msg_id not in commands or msg.get("type") != "result":
                continue
            if not msg.get("success"):
                raise RuntimeError(f"Home Assistant WebSocket {commands[msg_id]} fehlgeschlagen: {msg.get('error')}")
            results[int(msg_id)] = msg.get("result")
        devices = results.get(1, [])
        entities = results.get(2, [])
        if not isinstance(devices, list) or not isinstance(entities, list):
            raise RuntimeError("Home Assistant lieferte unerwartete Registry-Daten")
        return (
            [item for item in devices if isinstance(item, dict)],
            [item for item in entities if isinstance(item, dict)],
        )
    finally:
        try:
            _ws_send_frame(sock, b"", 0x8)
        except Exception:
            pass
        sock.close()


def _ha_ws_result(command: dict[str, Any], timeout: float = 20.0) -> Any:
    """Send one authenticated HA command and return its native JSON result."""
    if not TOKEN:
        raise RuntimeError('SUPERVISOR_TOKEN fehlt')
    with socket.create_connection(('supervisor', 80), timeout=timeout) as sock:
        sock.settimeout(timeout)
        key=base64.b64encode(secrets.token_bytes(16)).decode('ascii')
        headers=(
            'GET /core/websocket HTTP/1.1\r\nHost: supervisor\r\n'
            'Upgrade: websocket\r\nConnection: Upgrade\r\n'
            f'Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n'
            f'Authorization: Bearer {TOKEN}\r\n\r\n'
        )
        sock.sendall(headers.encode('ascii'))
        preamble=b''
        while b'\r\n\r\n' not in preamble and len(preamble)<65536:
            chunk=sock.recv(1)
            if not chunk:break
            preamble+=chunk
        status=preamble.split(b'\r\n',1)[0]
        if b' 101 ' not in status:
            raise RuntimeError(f'HA WebSocket-Handshake verweigert: {status[:180]!r}')
        hello=_ws_recv_message(sock)
        if hello.get('type')!='auth_required':
            raise RuntimeError('HA WebSocket bereitete die Anmeldung nicht vor')
        _ws_send_frame(sock,json.dumps({'type':'auth','access_token':TOKEN}).encode('utf-8'))
        auth=_ws_recv_message(sock)
        if auth.get('type')!='auth_ok':
            raise RuntimeError('Home Assistant verweigert Supervisor-Anmeldung')
        message={'id':1,**command}
        _ws_send_frame(sock,json.dumps(message).encode('utf-8'))
        while True:
            answer=_ws_recv_message(sock)
            if answer.get('id')!=1 or answer.get('type')!='result':
                continue
            if not answer.get('success'):
                error=answer.get('error') or {}
                if isinstance(error, dict):
                    raise StoreCommandError(str(error.get("code") or ""), str(error.get("message") or ""))
                raise RuntimeError(str(error))
            return answer.get("result")


def _ha_ws_single_command(command: dict[str, Any], timeout: float = 20.0) -> dict[str, Any]:
    result = _ha_ws_result(command, timeout)
    if not isinstance(result, dict):
        raise RuntimeError("Ungültiges Gruppen-API-Ergebnis")
    return result



def _supply_groups_workspace() -> dict[str,Any]:
    try:
        result=_ha_ws_single_command({'type':'pv_manager/supply_groups_get'})
        return {'ok':True,'result':result,'read_only':False}
    except Exception as exc:
        # Read-only display from known config entries. Never write the .storage
        # config-entry files: Home Assistant is the only owner of its options.
        entries=[e for e in _config_entries() if e.get('domain')=='pv_manager']
        if not entries:
            raise RuntimeError('Keine PV-Manager-Integration gefunden') from exc
        entry=entries[0]
        data=entry.get('data') if isinstance(entry.get('data'),dict) else {}
        options=entry.get('options') if isinstance(entry.get('options'),dict) else {}
        merged={**data,**options}
        wallboxes=merged.get('wallboxes',[])
        config=merged.get('supply_group_management',{
            'schema_version':1,'enabled':False,'groups':[],'assignments':{},
            'phase_wiring':{},'strategy':'equal','rotation_seconds':900,
            'hardware_failsafe_acknowledged':False,'charger_priority':{},'charger_weight':{},
        })
        return {'ok':True,'read_only':True,'error':str(exc),
                'result':{'entry_id':entry.get('entry_id'),
                          'config':config,
                          'wallboxes':[{'id':str(w.get('id')),'name':str(w.get('name') or w.get('id'))}
                                       for w in wallboxes if isinstance(w,dict) and w.get('id')]}}


def _supply_groups_save(data:dict[str,Any])->dict[str,Any]:
    if not isinstance(data,dict) or set(data)-{'config','entry_id'} or not isinstance(data.get('config'),dict):
        raise RuntimeError('Ungültige Gruppen-Konfigurationsanfrage')
    # The HA API validates the entire topology, authenticated admin rights and
    # saved option readback; this Setup Assistant is never another authority.
    return _ha_ws_single_command({'type':'pv_manager/supply_groups_set',
                                  'config':data['config'],
                                  **({'entry_id':data['entry_id']} if data.get('entry_id') else {})})


def _storage(name: str) -> dict[str, Any]:
    roots = list(dict.fromkeys([CONFIG_DIR, Path("/homeassistant"), Path("/config")]))
    for root in roots:
        value = _json_load(root / ".storage" / name, None)
        if isinstance(value, dict):
            return value
    return {}


def _storage_config_entries() -> list[dict[str, Any]]:
    data = _storage("core.config_entries").get("data", {})
    entries = data.get("entries", []) if isinstance(data, dict) else []
    return [entry for entry in entries if isinstance(entry, dict)]


def _config_entries() -> list[dict[str, Any]]:
    api_entries: list[dict[str, Any]] = []
    try:
        entries = _core_request("config/config_entries/entry")
        if isinstance(entries, list):
            api_entries = [entry for entry in entries if isinstance(entry, dict)]
    except Exception:
        pass
    stored = _storage_config_entries()
    if stored:
        api_by_id = {str(e.get("entry_id")): e for e in api_entries if e.get("entry_id")}
        return [{**entry, **api_by_id.get(str(entry.get("entry_id")), {})} for entry in stored]
    return api_entries



_SECRET_FIELD_RE = re.compile(r"(?:^|[._])(?:api_?key|local_?key|token|password|passwd|secret|private_?key|access_?key|refresh_?token|credential)(?:$|_)", re.I)
_ADDRESS_FIELD_RE = re.compile(r"(?:host|hostname|ip|address|url|port|unit|device_?id|entry_?id|resource_?id|vin)$", re.I)


def _masked_secret(value: Any) -> Any:
    if value is None:
        return None
    text = str(value)
    if not text:
        return ""
    if len(text) <= 6:
        return "••••••"
    return f"{text[:2]}••••••{text[-2:]}"


def _service_value(value: Any, *, key: str = "", reveal: bool = False) -> Any:
    """Return a UI-safe copy; credentials are masked unless explicitly revealed."""

    if _SECRET_FIELD_RE.search(str(key)):
        return value if reveal else _masked_secret(value)
    if isinstance(value, dict):
        return {str(k): _service_value(v, key=str(k), reveal=reveal) for k, v in value.items()}
    if isinstance(value, list):
        return [_service_value(v, key=key, reveal=reveal) for v in value]
    return value


def _flatten_service_fields(value: Any, *, prefix: str = "") -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if isinstance(value, dict):
        for key, item in value.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            if isinstance(item, (dict, list)):
                rows.extend(_flatten_service_fields(item, prefix=path))
            elif item is not None:
                rows.append({"key": path, "value": item})
    elif isinstance(value, list):
        for idx, item in enumerate(value):
            path = f"{prefix}[{idx}]"
            if isinstance(item, (dict, list)):
                rows.extend(_flatten_service_fields(item, prefix=path))
            elif item is not None:
                rows.append({"key": path, "value": item})
    return rows


def _service_info(*, reveal: bool = False) -> dict[str, Any]:
    """Collect addresses, IDs and credentials for service work.

    This endpoint is intentionally separate from diagnostics/state entities so
    credentials never enter Recorder or ordinary diagnostic exports.
    """

    try:
        profile_domains = {
            str(profile.installation.get("domain") or "")
            for profile in _profiles()
            if isinstance(profile.installation, dict)
        }
    except Exception:
        profile_domains = set()
    relevant_domains = {
        domain for domain in profile_domains if domain
    } | {
        "pv_manager", "tuya_local", "tesla_fleet", "solcast_solar",
        "modbus_manager", "sungrow", "mqtt", "shelly",
    }

    _devices, registry_entities = _registry_snapshot()
    entities_by_entry: dict[str, list[dict[str, Any]]] = {}
    for entity in registry_entities:
        entry_ids = entity.get("config_entry_id") or entity.get("config_entry_ids")
        if isinstance(entry_ids, str):
            ids = [entry_ids]
        elif isinstance(entry_ids, list):
            ids = [str(v) for v in entry_ids if v]
        else:
            ids = []
        for entry_id in ids:
            entities_by_entry.setdefault(str(entry_id), []).append({
                "entity_id": entity.get("entity_id"),
                "device_id": entity.get("device_id"),
                "unique_id": entity.get("unique_id"),
                "platform": entity.get("platform"),
            })

    integrations: list[dict[str, Any]] = []
    for entry in _storage_config_entries():
        domain = str(entry.get("domain") or "")
        if domain not in relevant_domains:
            continue
        raw = {
            "entry_id": entry.get("entry_id"),
            "domain": domain,
            "title": entry.get("title"),
            "data": entry.get("data") if isinstance(entry.get("data"), dict) else {},
            "options": entry.get("options") if isinstance(entry.get("options"), dict) else {},
        }
        display = _service_value(raw, reveal=reveal)
        flat_raw = _flatten_service_fields(raw)
        addresses = [row for row in flat_raw if _ADDRESS_FIELD_RE.search(str(row.get("key") or ""))]
        secrets_rows = [row for row in flat_raw if _SECRET_FIELD_RE.search(str(row.get("key") or ""))]
        integrations.append({
            **display,
            "addresses": _service_value(addresses, reveal=reveal),
            "secrets": [
                {"key": row.get("key"), "value": row.get("value") if reveal else _masked_secret(row.get("value"))}
                for row in secrets_rows
            ],
            "entities": sorted(entities_by_entry.get(str(entry.get("entry_id") or ""), []), key=lambda x: str(x.get("entity_id") or "")),
        })

    local_service: dict[str, Any] = {}
    shelly = _json_load(SHELLY_CREDENTIALS_FILE, {})
    if isinstance(shelly, dict) and shelly:
        local_service["shelly_phase_credentials"] = _service_value(shelly, key="credentials", reveal=reveal)

    return {
        "ok": True,
        "revealed": bool(reveal),
        "warning": "Sensible Werte nur für lokalen Service verwenden und nicht in Diagnose-Logs oder Screenshots teilen.",
        "integrations": integrations,
        "local_service": local_service,
    }


def _registry_snapshot() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    ws_error: Exception | None = None
    try:
        devices, entities = _ha_ws_registry_snapshot()
        if devices or entities:
            return devices, entities
    except Exception as exc:
        ws_error = exc
    data_d = _storage("core.device_registry").get("data", {})
    data_e = _storage("core.entity_registry").get("data", {})
    devices = data_d.get("devices", []) if isinstance(data_d, dict) else []
    entities = data_e.get("entities", []) if isinstance(data_e, dict) else []
    fallback_devices = [d for d in devices if isinstance(d, dict)]
    fallback_entities = [e for e in entities if isinstance(e, dict)]
    if fallback_devices or fallback_entities:
        return fallback_devices, fallback_entities
    try:
        states = _core_request("states")
        if isinstance(states, list) and states:
            return [], [{"entity_id": x.get("entity_id"), "platform": "", "device_id": None} for x in states if isinstance(x, dict)]
    except Exception:
        pass
    if ws_error:
        raise RuntimeError(f"HA-Geräteregistry nicht lesbar: {ws_error}") from ws_error
    return [], []


def _devices() -> list[dict[str, Any]]:
    return _registry_snapshot()[0]


def _entities() -> list[dict[str, Any]]:
    return _registry_snapshot()[1]

def _installed_domains() -> set[str]:
    return {str(entry.get("domain", "")) for entry in _config_entries() if entry.get("domain")}


DEVICE_KINDS = {"inverters": "inverter", "batteries": "battery", "wallboxes": "wallbox",
                "heat_pumps": "heat_pump", "appliances": "appliance", "vehicles": "vehicle"}
DEVICE_MODEL_KEYS = tuple(DEVICE_KINDS)


def _model_device_count(model: dict[str, Any] | None) -> int:
    if not isinstance(model, dict):
        return 0
    return sum(len(model.get(key, [])) if isinstance(model.get(key), list) else 0 for key in DEVICE_MODEL_KEYS)


def _entry_fingerprint(entry: dict[str, Any]) -> str:
    """Fingerprint the config-entry state used as the base for a setup draft."""
    payload = {
        "entry_id": str(entry.get("entry_id") or ""),
        "version": int(entry.get("version") or 0),
        "minor_version": int(entry.get("minor_version") or 0),
        "data": entry.get("data") if isinstance(entry.get("data"), dict) else {},
        "options": entry.get("options") if isinstance(entry.get("options"), dict) else {},
    }
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _safe_mapping_dict(raw: Any) -> dict[str, str]:
    if not isinstance(raw, dict):
        return {}
    return {
        str(role): str(entity_id)
        for role, entity_id in raw.items()
        if isinstance(role, str) and isinstance(entity_id, str) and entity_id
    }


def _copy_model_device(item: dict[str, Any], kind_key: str, known: dict[str, "Profile"]) -> dict[str, Any] | None:
    """Copy a configured/setup device without discarding stable identity or mappings."""

    profile_id = str(item.get("profile") or item.get("device_profile") or "").strip()
    if not profile_id:
        return None
    profile = known.get(profile_id)
    default_name = profile.display_name if profile else profile_id
    # Preserve unknown future per-device settings so a Setup-Assistant round trip
    # cannot silently erase them. Sensitive values are kept for runtime use but
    # redacted from diagnostics/debug exports elsewhere.
    try:
        device: dict[str, Any] = json.loads(json.dumps(item))
    except (TypeError, ValueError):
        device = {}
    device.pop("_origin", None)
    prefix = DEVICE_KINDS.get(kind_key, "device")
    device["id"] = str(item.get("id") or f"{prefix}_{secrets.token_hex(4)}")[:160]
    device["profile"] = profile_id
    device["name"] = str(item.get("name") or item.get("device_name") or default_name)[:120]
    mappings = _safe_mapping_dict(item.get("mappings"))
    if mappings:
        device["mappings"] = mappings
    elif "mappings" in device:
        device["mappings"] = {}

    connection = item.get("connection") if isinstance(item.get("connection"), dict) else {}
    if connection.get("host"):
        device["connection"] = {
            "host": str(connection.get("host"))[:255],
            "port": int(connection.get("port") or 502),
            "unit": int(connection.get("unit") or 1),
            "source": str(connection.get("source") or "configured")[:64],
            "selected_model": str(connection.get("selected_model") or "")[:120],
            "modbus_type": str(connection.get("modbus_type") or "")[:32],
        }
    else:
        device.pop("connection", None)

    ha = item.get("ha") if isinstance(item.get("ha"), dict) else {}
    ha_device_id = str(ha.get("device_id") or item.get("ha_device_id") or "").strip()
    ha_config_entry_id = str(ha.get("config_entry_id") or item.get("ha_config_entry_id") or "").strip()
    if ha_device_id or ha_config_entry_id:
        device["ha"] = {
            "device_id": ha_device_id or None,
            "config_entry_id": ha_config_entry_id or None,
        }
    else:
        device.pop("ha", None)
    device.pop("ha_device_id", None)
    device.pop("ha_config_entry_id", None)

    if kind_key == "batteries":
        device.update(_clean_battery_settings(item))
    if kind_key == "vehicles" and item.get("wallbox_id"):
        device["wallbox_id"] = str(item.get("wallbox_id"))[:160]
    return device


def _enrich_ha_anchor(device: dict[str, Any], entity_index: dict[str, dict[str, Any]]) -> None:
    """Derive a stable HA device/config-entry anchor from preserved mappings."""
    ha = device.get("ha") if isinstance(device.get("ha"), dict) else {}
    if ha.get("device_id"):
        return
    anchors: list[tuple[str, str]] = []
    for entity_id in _safe_mapping_dict(device.get("mappings")).values():
        entry = entity_index.get(entity_id)
        if not entry:
            continue
        device_id = str(entry.get("device_id") or "")
        config_entry_id = str(entry.get("config_entry_id") or "")
        if device_id:
            anchors.append((device_id, config_entry_id))
    if not anchors:
        return
    device_id, config_entry_id = anchors[0]
    # Do not fabricate a single-device anchor when preserved mappings already
    # span several HA devices; keep mappings, but leave discovery unanchored.
    if any(item[0] != device_id for item in anchors):
        return
    device["ha"] = {"device_id": device_id, "config_entry_id": config_entry_id or None}


def _configured_pv_manager_model() -> dict[str, Any]:
    """Return the complete installed PV Manager topology for lossless editing."""

    known = {p.profile_id: p for p in _profiles()}
    entries = [e for e in _config_entries() if str(e.get("domain") or "") == "pv_manager"]
    if not entries:
        return {}
    # Prefer an enabled entry. PV Manager is single-installation in normal operation.
    entry = next((e for e in entries if not e.get("disabled_by")), entries[0])
    data = entry.get("data") if isinstance(entry.get("data"), dict) else {}
    options = entry.get("options") if isinstance(entry.get("options"), dict) else {}
    merged = {**data, **options}
    model: dict[str, Any] = {
        "version": SETUP_PLAN_VERSION,
        "installation_name": str(merged.get("installation_name") or entry.get("title") or "PV Manager"),
        "forecast_profile": str(merged.get("forecast_profile") or "none"),
        "source": "pv_manager_config",
        "entry_id": str(entry.get("entry_id") or ""),
        "base": {
            "entry_id": str(entry.get("entry_id") or ""),
            "entry_version": int(entry.get("version") or 0),
            "fingerprint": _entry_fingerprint(entry),
        },
    }
    try:
        _devices, registry_entities = _registry_snapshot()
        entity_index = {str(item.get("entity_id")): item for item in registry_entities if item.get("entity_id")}
    except Exception:
        entity_index = {}
    list_fallbacks = {
        "inverters": ("inverter_profile", "inverter"),
        "batteries": ("battery_profile", "battery"),
        "wallboxes": ("wallbox_profile", "wallbox"),
        "heat_pumps": (None, "heat_pump"),
        "appliances": (None, "appliance"),
        "vehicles": ("vehicle_profile", "vehicle"),
    }
    for key, (legacy_key, _kind) in list_fallbacks.items():
        raw = merged.get(key)
        values = raw if isinstance(raw, list) else []
        devices: list[dict[str, Any]] = []
        for item in values:
            if isinstance(item, dict):
                copied = _copy_model_device(item, key, known)
                if copied:
                    _enrich_ha_anchor(copied, entity_index)
                    copied["_origin"] = "pv_manager_config"
                    devices.append(copied)
        # An explicit empty list is authoritative. Current entries keep compatibility
        # defaults such as vehicle_profile=wallbox_only even for homes without a car.
        if not isinstance(raw, list) and legacy_key:
            legacy_profile = str(merged.get(legacy_key) or "").strip()
            if legacy_profile and legacy_profile != "none":
                legacy_item: dict[str, Any] = {"profile": legacy_profile}
                if key == "vehicles":
                    legacy_item["name"] = str(merged.get("vehicle_name") or "Fahrzeug")
                copied = _copy_model_device(legacy_item, key, known)
                if copied:
                    _enrich_ha_anchor(copied, entity_index)
                    copied["_origin"] = "pv_manager_config"
                    devices.append(copied)
        model[key] = devices
    return model


def _tag_model_origin(model: dict[str, Any], origin: str) -> dict[str, Any]:
    out = json.loads(json.dumps(model)) if isinstance(model, dict) else {}
    out["source"] = origin
    for key in DEVICE_MODEL_KEYS:
        for item in out.get(key, []) if isinstance(out.get(key), list) else []:
            if isinstance(item, dict):
                item["_origin"] = origin
    return out


def _new_plant_problem(model: dict[str, Any]) -> str:
    if not model.get("inverters") and model.get("skip_inverters") is not True:
        return "Wähle unter WR einen Wechselrichter für die Anlage aus."
    if not model.get("batteries") and model.get("skip_batteries") is not True:
        return "Wähle unter Speicher einen Batteriespeicher für die Anlage aus."
    return ""


def _legacy_mm_rows(model: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        row for key in DEVICE_MODEL_KEYS for row in model.get(key, [])
        if isinstance(row, dict) and isinstance(row.get("ha"), dict)
        and str(row["ha"].get("device_id") or "").startswith("mm:")
    ]


def _repair_mm_rows(rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    candidates = _scan_profiles()
    for row in rows:
        matches = [
            item["device"] for item in candidates
            if item["profile_id"] == row["profile"]
            and item.get("legacy_mm_id") == row["ha"]["device_id"]
        ]
        if len(matches) == 1 and matches[0].get("id"):
            row["ha"] = {"device_id": matches[0]["id"], "config_entry_id": matches[0]["config_entry_id"]}


def _installation_model() -> dict[str, Any]:
    """Build the editable setup model without letting stale drafts replace live config."""

    configured = _configured_pv_manager_model()
    pending_raw = _json_load(PENDING_PLAN, {})
    draft_raw = _json_load(DRAFT_FILE, {})
    pending = _tag_model_origin(pending_raw, "pending_setup") if isinstance(pending_raw, dict) and pending_raw else {}
    draft = _tag_model_origin(draft_raw, "draft") if isinstance(draft_raw, dict) and draft_raw else {}

    configured_base = configured.get("base") if isinstance(configured.get("base"), dict) else {}
    configured_fp = str(configured_base.get("fingerprint") or "")

    def _compatible_edit(model: dict[str, Any]) -> bool:
        if not isinstance(model, dict) or not model:
            return False
        # Fresh installations have no base fingerprint. Existing installations
        # may resume only drafts/plans created from the still-current config.
        if not configured_fp:
            return bool(_model_device_count(model) or model.get("removed_device_ids") or
                        (not model.get("base") and "installation_name" in model))
        base = model.get("base") if isinstance(model.get("base"), dict) else {}
        return str(base.get("fingerprint") or "") == configured_fp

    base: dict[str, Any] = configured if configured else {}
    base_source = "pv_manager_config" if configured else "empty"
    if _compatible_edit(pending):
        base, base_source = pending, "pending_setup"
    if _compatible_edit(draft):
        # Draft is the most recent user-edit surface and therefore wins over a
        # saved pending plan while its optimistic-lock base is still valid.
        base, base_source = draft, "draft"
    if not configured and not base:
        if pending:
            base, base_source = pending, "pending_setup"
        elif draft:
            base, base_source = draft, "draft"

    if not isinstance(base, dict):
        base = {}
    active = {
        "version": int(base.get("version") or SETUP_PLAN_VERSION),
        "base": dict(base.get("base") or configured.get("base") or {}),
        "skip_inverters": base.get("skip_inverters") is True,
        "skip_batteries": base.get("skip_batteries") is True,
        "removed_device_ids": list(base.get("removed_device_ids") or []),
        "installation_name": str(base.get("installation_name") or configured.get("installation_name") or "PV Manager"),
        "forecast_profile": str(base.get("forecast_profile") or configured.get("forecast_profile") or "none"),
    }
    for key in DEVICE_MODEL_KEYS:
        active[key] = list(base.get(key, [])) if isinstance(base.get(key), list) else []

    # A later autosave may differ from the explicit handoff. Never send a
    # returning user to confirm an older plan merely because the file exists.
    def handoff_content(model: dict[str, Any]) -> dict[str, Any]:
        fields = {key: model.get(key) for key in ("base", "installation_name", "forecast_profile", "removed_device_ids")}
        fields.update({key: model.get(key) is True for key in ("skip_inverters", "skip_batteries")})
        for key in DEVICE_MODEL_KEYS:
            fields[key] = [
                {field: value for field, value in device.items() if field != "_origin"}
                for device in model.get(key, []) if isinstance(device, dict)
            ]
        return fields

    legacy_rows = _legacy_mm_rows(active)
    plan_ready = (
        bool(pending) and base_source in {"draft", "pending_setup"}
        and bool(configured or not _new_plant_problem(active))
        and not legacy_rows and handoff_content(pending) == handoff_content(active)
    )
    if legacy_rows:
        # A repaired draft must still be explicitly published to replace the old plan on disk.
        try:
            _repair_mm_rows(legacy_rows)
        except (OSError, RuntimeError):
            pass  # Preserve the original anchors for a later registry refresh.
    return {
        "source": base_source,
        "plan_ready": plan_ready,
        "active": active,
        "configured": configured,
        "configured_count": _model_device_count(configured),
        "pending_count": _model_device_count(pending),
        "draft_count": _model_device_count(draft),
    }


def _split(value: str | None) -> list[str]:
    return [item.strip() for item in (value or "").split(",") if item.strip()]


@dataclass
class Profile:
    profile_id: str
    kind: str
    display_name: str
    integrations: list[str]
    manufacturers: list[str]
    models: list[str]
    backend: dict[str, Any]
    installation: dict[str, Any]
    discovery: dict[str, Any]
    setup: dict[str, Any]
    vehicle_capabilities: dict[str, Any]
    requires_climate: bool = False
    require_identity: bool = False
    has_grid_meter: bool = False


def _profiles() -> list[Profile]:
    result: list[Profile] = []
    if not PAYLOAD.exists():
        return result
    with zipfile.ZipFile(PAYLOAD) as zf:
        for name in sorted(zf.namelist()):
            if not name.startswith("custom_components/pv_manager/profiles/") or not name.endswith(".xml"):
                continue
            root = ElementTree.fromstring(zf.read(name))
            match = root.find("match")
            backend = root.find("backend")
            installation = root.find("installation")
            discovery = root.find("discovery")
            setup = root.find("setup")
            vehicle_capabilities = root.find("vehicleCapabilities")
            probes = []
            if discovery is not None:
                for probe in discovery.findall("probe"):
                    probes.append(dict(probe.attrib))
            setup_fields = []
            if setup is not None:
                for field in setup.findall("field"):
                    setup_fields.append(dict(field.attrib))
            result.append(Profile(
                profile_id=root.get("id", ""),
                kind=root.get("kind", ""),
                display_name=(root.findtext("displayName") or root.get("id", "")).strip(),
                has_grid_meter=root.find("./entities/entity[@role='grid_power']") is not None,
                requires_climate=root.find("./entities/entity[@domains='climate'][@required='true']") is not None,
                require_identity=match is not None and match.get("requireIdentity") == "true",
                integrations=_split(match.get("integrations") if match is not None else None),
                manufacturers=_split(match.get("manufacturers") if match is not None else None),
                models=_split(match.get("models") if match is not None else None),
                backend=(dict(backend.attrib) if backend is not None else {"type": "existing", "preferred": "false"}),
                installation=(dict(installation.attrib) if installation is not None else {"method": "existing"}),
                discovery=(dict(discovery.attrib, probes=probes) if discovery is not None else {"method": "none", "probes": []}),
                setup={"fields": setup_fields},
                vehicle_capabilities=(dict(vehicle_capabilities.attrib) if vehicle_capabilities is not None else {}),
            ))
    return result


def _matches(value: str, patterns: list[str]) -> bool:
    if not value or not patterns:
        return False
    return any(fnmatch.fnmatch(value.casefold(), pattern.casefold()) for pattern in patterns)


def _specific_matches(value: str, patterns: list[str]) -> bool:
    """Match registry identity fields without treating a bare '*' as identity."""
    if not value or not patterns:
        return False
    specific = [p for p in patterns if str(p).strip() not in {"", "*"}]
    return _matches(value, specific)


def _direct_modbus_manager_matches(profile: Profile, hubs: list[dict[str, Any]]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """Return all exact Modbus Manager template matches, never a shared-parent guess."""
    backend = profile.backend or {}
    if backend.get("type") != "modbus_manager":
        return []

    # Shared logical battery profiles such as Fronius/BYD or SolaX Triple Power
    # may intentionally reuse the inverter template.  That does not prove that the
    # battery exists.  Only accept them automatically when their own template key
    # is distinct from the parent profile (e.g. Sungrow SBR).
    shared = str(backend.get("sharedWithProfile") or "").strip()
    if shared:
        parent = next((p for p in _profiles() if p.profile_id == shared), None)
        if parent:
            own_key = str(backend.get("templateKey") or backend.get("template") or "").casefold()
            parent_key = str(parent.backend.get("templateKey") or parent.backend.get("template") or "").casefold()
            if own_key and own_key == parent_key:
                return []

    wanted = {
        str(backend.get("templateKey") or "").casefold(),
        str(backend.get("template") or "").casefold(),
    } - {""}
    if not wanted:
        return []
    matches = []
    for hub in hubs:
        for device in hub.get("devices", []):
            if not isinstance(device, dict):
                continue
            keys = {
                str(device.get("template_key") or "").casefold(),
                str(device.get("template") or "").casefold(),
            } - {""}
            if wanted & keys:
                matches.append((hub, device))
    return matches


def _registry_entry_ids(raw: Any) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, str):
        return [raw]
    if isinstance(raw, dict):
        candidate = raw.get("entry_id") or raw.get("id")
        return [str(candidate)] if candidate else []
    if isinstance(raw, (list, tuple, set)):
        out: list[str] = []
        for item in raw:
            if isinstance(item, str):
                out.append(item)
            elif isinstance(item, dict):
                candidate = item.get("entry_id") or item.get("id")
                if candidate:
                    out.append(str(candidate))
            elif isinstance(item, (list, tuple)) and item:
                # Config subentries may be serialised as [entry_id, subentry_id].
                out.append(str(item[0]))
        return out
    return []

def _mm_registry_device(hub: dict[str, Any], logical: dict[str, Any], devices: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Resolve the logical Modbus subdevice inside its owning HA config entry."""
    entry_id = hub.get("entry_id")
    if not entry_id:
        return None
    unit = str(logical.get("slave_id", 1))
    logical_id = logical.get("device_entry_id")
    if not logical_id and logical.get("template_key"):
        prefix = str(logical.get("prefix") or "device").strip() or "device"
        logical_id = f"{prefix}_{unit}_{logical['template_key']}"
    hub_id = f"modbus_manager_{hub.get('host')}_{hub.get('port', 502)}_"
    # Older Modbus Manager releases registered devices by slave ID alone.
    unique_unit = sum(str(d.get("slave_id", 1)) == unit for d in hub["devices"]) == 1
    identifiers = []
    if logical_id:
        identifiers.append(hub_id + str(logical_id))
    if unique_unit:
        identifiers.append(hub_id + "slave_" + unit)
    eligible = [
        d for d in devices if d.get("id")
        and entry_id in _registry_entry_ids(d.get("config_entries") or d.get("config_entry_id"))
    ]
    for identifier in identifiers:
        matches = [
            d for d in eligible if any(
                isinstance(pair, (list, tuple)) and tuple(pair) == (MODBUS_MANAGER_DOMAIN, identifier)
                for pair in d.get("identifiers") or []
            )
        ]
        if matches:
            return matches[0] if len(matches) == 1 else None
    # An address change may leave the old endpoint in the registry identifier.
    # The owning entry AND logical subdevice must still be unique.
    if logical_id:
        suffix = f"_{hub.get('port', 502)}_{logical_id}"
        matches = [
            d for d in eligible if any(
                isinstance(pair, (list, tuple)) and len(pair) == 2
                and pair[0] == MODBUS_MANAGER_DOMAIN and isinstance(pair[1], str)
                and pair[1].startswith("modbus_manager_") and pair[1].endswith(suffix)
                for pair in d.get("identifiers") or []
            )
        ]
        if len(matches) == 1:
            return matches[0]
    return None


def _scan_profiles() -> list[dict[str, Any]]:
    """Match profiles against HA registries with several independent signals.

    Newer HA versions do not always expose the device/config-entry relationship in
    exactly the same shape for every integration.  Therefore a profile may be
    recognised from a device link, from the entity platform itself, or (for
    integration-specific domains) from an installed config entry.  Generic
    transports such as ``modbus``/``mqtt`` never become a device hit on their own.
    """
    entries = _config_entries()
    entry_by_id = {str(e.get("entry_id")): e for e in entries if e.get("entry_id")}
    installed = _installed_domains()
    devices, entities = _registry_snapshot()
    device_by_id = {str(d.get("id")): d for d in devices if d.get("id")}

    device_platforms: dict[str, set[str]] = {}
    device_entity_domains: dict[str, set[str]] = {}
    platform_entities: dict[str, list[dict[str, Any]]] = {}
    devices_with_battery_soc: set[str] = set()
    devices_with_pv_power: set[str] = set()

    for ent in entities:
        platform = str(ent.get("platform") or "")
        if platform:
            platform_entities.setdefault(platform, []).append(ent)
        device_id = str(ent.get("device_id") or "")
        entity_id = str(ent.get("entity_id") or "")
        entity_domain = entity_id.split(".", 1)[0] if "." in entity_id else ""
        if device_id and entity_domain:
            device_entity_domains.setdefault(device_id, set()).add(entity_domain)
            if entity_domain == "sensor":
                identity = " ".join(str(ent.get(key) or "") for key in ("entity_id", "translation_key")).casefold()
                if re.search(r"(?:^|[._ ])(?:pv_power|solar_power|total_dc_power|active_pv_power|ac_power|power_production)(?:$|[._ ])", identity):
                    if not re.search(r"(?:^|[._ ])(?:battery|rated|max|limit|target|setpoint)(?:$|[._ ])", identity):
                        devices_with_pv_power.add(device_id)
                if re.search(r"(?:^|[._ ])(?:soc|state_of_charge|battery_level)(?:$|[._ ])", identity):
                    if not re.search(r"(?:^|[._ ])(?:target|limit|min|max|reserve|setpoint)(?:$|[._ ])", identity):
                        devices_with_battery_soc.add(device_id)
        if device_id and platform:
            device_platforms.setdefault(device_id, set()).add(platform)
        for config_entry_id in _registry_entry_ids(ent.get("config_entry_id") or ent.get("config_entries")):
            entry = entry_by_id.get(config_entry_id)
            domain = str(entry.get("domain") or "") if entry else ""
            if device_id and domain:
                device_platforms.setdefault(device_id, set()).add(domain)

    for device in devices:
        device_id = str(device.get("id") or "")
        if not device_id:
            continue
        raw_entries = device.get("config_entries")
        if raw_entries is None:
            raw_entries = device.get("config_entry_id")
        for entry_id in _registry_entry_ids(raw_entries):
            entry = entry_by_id.get(entry_id)
            if entry and entry.get("domain"):
                device_platforms.setdefault(device_id, set()).add(str(entry.get("domain")))

    # Domains below are transports/shared helpers.  Merely having one configured
    # is not evidence that a particular PV device profile is installed.
    generic_domains = {
        "modbus", "modbus_manager", "mqtt", "rest", "template", "command_line", "esphome",
        "matter", "zha", "zwave_js", "homekit_controller",
    }
    # These integrations represent heat pumps / air-conditioning systems rather
    # than a generic appliance hub. Other multi-appliance integrations (LG ThinQ,
    # SmartThings, Midea, ...) need an actual climate entity or a model match.
    heat_pump_only_domains = {
        "nibe_heatpump", "myuplink", "stiebel_eltron", "melcloud", "melcloud_home",
        "daikin", "mitsubishi_comfort", "fujitsu_fglair", "advantage_air",
        "actron_air", "sensibo", "intesishome", "panasonic_aquarea", "toshiba_ac", "toshiba_ac_community",
    }
    heat_pump_model_required_domains = {
        # These clouds also expose boilers/other heating systems. A climate entity
        # alone is therefore not proof of a thermodynamic heat pump.
        "vicare", "mypyllant", "bosch_buderus_heating",
    }

    results: list[dict[str, Any]] = []
    all_entity_platforms = set(platform_entities)
    mm_inventory = _modbus_manager_inventory()
    for profile in _profiles():
        best_score = 0
        evidence: list[str] = []
        best_device: dict[str, Any] | None = None

        # Exact Modbus Manager template identity is strong evidence.  The shared
        # backend name itself is deliberately ignored because otherwise every
        # Modbus device looks like every Modbus-backed profile.
        mm_matches = _direct_modbus_manager_matches(profile, mm_inventory)
        if mm_matches:
            for hub, logical in mm_matches:
                device = _mm_registry_device(hub, logical, devices)
                template = str(logical.get("template_key") or logical.get("template") or "")
                unit = logical.get("slave_id", 1)
                label = logical.get("prefix") or logical.get("template") or template
                results.append({
                    **asdict(profile), "score": 220,
                    "evidence": [f"modbus_manager_template:{template}"],
                    "legacy_mm_id": f"mm:{hub.get('entry_id')}:{template}:{unit}",
                    "requires_registry_device": device is None,
                    "modbus_endpoint": {"host": hub.get("host"), "port": hub.get("port"), "unit": unit},
                    "device": {
                        "id": device["id"] if device else None,
                        "config_entry_id": hub.get("entry_id"),
                        "name": (device or {}).get("name_by_user") or (device or {}).get("name")
                                or f"{hub.get('title') or 'Modbus Manager'} · {label} (Slave {unit})",
                        "manufacturer": (device or {}).get("manufacturer"),
                        "model": logical.get("selected_model") or logical.get("template") or template,
                    },
                    "dependency_installed": True,
                    "registry_debug": {"devices": len(devices), "entities": len(entities), "config_entries": len(entries)},
                })
            continue

        if profile.require_identity:
            matched = False
            for device in devices:
                device_id = str(device.get("id") or "")
                platforms = device_platforms.get(device_id, set())
                required_domain = "climate" if profile.requires_climate else "sensor"
                if not device_id or required_domain not in device_entity_domains.get(device_id, set()):
                    continue
                if profile.kind == "inverter" and device_id not in devices_with_pv_power:
                    continue
                if profile.kind == "battery" and device_id not in devices_with_battery_soc:
                    continue
                if profile.integrations and not platforms.intersection(profile.integrations):
                    continue
                if not (_specific_matches(str(device.get("manufacturer") or ""), profile.manufacturers)
                        and _specific_matches(str(device.get("model") or ""), profile.models)):
                    continue
                matched = True
                results.append({
                    **asdict(profile), "score": 170, "evidence": ["manufacturer", "model", "device_entities"],
                    "device": {k: device.get(k) for k in ("id", "name", "manufacturer", "model")},
                    "dependency_installed": True,
                })
            if not matched:
                results.append({**asdict(profile), "score": 0, "evidence": [], "device": None,
                                "dependency_installed": bool(profile.installation.get("domain") in installed)})
            continue

        for device in devices:
            score = 0
            reasons: list[str] = []
            platforms = device_platforms.get(str(device.get("id")), set())
            # Shared transports/backends are not device identity.  Only a concrete
            # integration (Tesla Fleet, Tuya Local, Solcast, …) anchors a match.
            integration_hits = {
                domain for domain in (set(profile.integrations) & platforms)
                if domain not in generic_domains
            }
            manufacturer = str(device.get("manufacturer") or "")
            model = str(device.get("model") or "")
            manufacturer_match = _specific_matches(manufacturer, profile.manufacturers)
            model_match = _specific_matches(model, profile.models)
            has_climate = "climate" in device_entity_domains.get(str(device.get("id") or ""), set())
            if profile.kind == "heat_pump" and integration_hits:
                # A shared appliance/heating cloud must not turn a refrigerator,
                # boiler or thermostat into a heat pump. Some heating clouds require
                # a heat-pump-specific model match; other shared appliance clouds need
                # a Climate entity. Heat-pump-only integrations are safe anchors.
                if integration_hits & heat_pump_model_required_domains:
                    if not model_match:
                        integration_hits = set()
                elif not (has_climate or bool(integration_hits & heat_pump_only_domains) or model_match):
                    integration_hits = set()
            anchored = bool(integration_hits)
            if integration_hits:
                score += 80
                reasons.append("integration:" + ",".join(sorted(integration_hits)))
            if manufacturer_match:
                score += 35
                reasons.append(f"manufacturer:{manufacturer}")
            if model_match:
                score += 35
                reasons.append(f"model:{model}")
            if profile.kind == "heat_pump" and has_climate:
                score += 25
                reasons.append("climate_entity")
            # Manufacturer/model without an owning integration are useful hints,
            # but never strong enough to appear as an installed-device candidate.
            if not anchored:
                score = min(score, 60)
            if score > best_score:
                best_score = score
                evidence = reasons
                best_device = device

        # Entity-platform fallback is valid only for concrete integrations.
        # In particular, modbus_manager/mqtt/matter are shared backends and do
        # not identify a manufacturer or model by themselves.
        entity_hits = {
            domain for domain in (set(profile.integrations) & all_entity_platforms)
            if domain not in generic_domains
        }
        if entity_hits and best_score < 80:
            matched_device: dict[str, Any] | None = None
            matched_domain = ""
            for domain in sorted(entity_hits):
                for ent in platform_entities.get(domain, []):
                    candidate = device_by_id.get(str(ent.get("device_id") or ""))
                    if not candidate:
                        continue
                    if profile.kind == "heat_pump":
                        device_id = str(candidate.get("id") or "")
                        has_climate = "climate" in device_entity_domains.get(device_id, set())
                        model = str(candidate.get("model") or "")
                        model_match = _specific_matches(model, profile.models)
                        if domain in heat_pump_model_required_domains and not model_match:
                            continue
                        if not (has_climate or domain in heat_pump_only_domains or model_match):
                            continue
                    matched_device = candidate
                    matched_domain = domain
                    break
                if matched_device:
                    break
            if matched_device:
                best_score = 80
                evidence = ["entity_platform:" + matched_domain]
                best_device = matched_device

        # A configured integration without any device/entity evidence is only a
        # weak hint.  Keep it below the UI candidate threshold to avoid phantoms.
        configured_hits = {
            domain for domain in profile.integrations
            if domain in installed and domain not in generic_domains
        }
        if configured_hits and best_score < 50:
            best_score = 50
            evidence = ["integration_configured:" + ",".join(sorted(configured_hits))]

        results.append({
            **asdict(profile),
            "score": best_score,
            "evidence": evidence,
            "device": {
                "id": best_device.get("id"),
                "name": best_device.get("name_by_user") or best_device.get("name"),
                "manufacturer": best_device.get("manufacturer"),
                "model": best_device.get("model"),
            } if best_device else None,
            "dependency_installed": bool(profile.installation.get("domain") in installed),
            "registry_debug": {
                "devices": len(devices),
                "entities": len(entities),
                "config_entries": len(entries),
            },
        })
    # One physical HA device may fit a generic profile and a specific one.  Keep
    # only the strongest candidate above the auto-selection threshold for each
    # kind/device pair (e.g. Tesla Fleet beats the generic vehicle profile).
    winners: dict[tuple[str, str], dict[str, Any]] = {}
    for item in results:
        device = item.get("device") or {}
        device_id = str(device.get("id") or "")
        if item.get("score", 0) < 70 or not device_id:
            continue
        key = (str(item.get("kind") or ""), device_id)
        current = winners.get(key)
        if current is None or int(item.get("score") or 0) > int(current.get("score") or 0):
            winners[key] = item
    winner_ids = {id(item) for item in winners.values()}
    for item in results:
        device = item.get("device") or {}
        if item.get("score", 0) >= 70 and device.get("id") and id(item) not in winner_ids:
            item["score"] = 60
            item["evidence"] = ["alternative_profile_suppressed"]

    results.sort(key=lambda item: (item["kind"], -item["score"], item["display_name"].casefold()))
    return results



def _primary_subnets() -> list[str]:
    """Return safe LAN scan ranges derived from Supervisor network data.

    Large networks are deliberately reduced to the /24 containing the Home Assistant
    host. The assistant never performs an Internet-wide or unrestricted scan.
    """

    try:
        data = _api("/network/info")
    except Exception:
        return []
    interfaces = data.get("interfaces", []) if isinstance(data, dict) else []
    if isinstance(interfaces, dict):
        interfaces = [dict(value, interface=key) for key, value in interfaces.items()]
    candidates: list[tuple[int, str]] = []
    for interface in interfaces if isinstance(interfaces, list) else []:
        if not isinstance(interface, dict):
            continue
        if interface.get("connected") is False or interface.get("enabled") is False:
            continue
        ipv4 = interface.get("ipv4")
        address: Any = None
        if isinstance(ipv4, dict):
            address = ipv4.get("ip_address") or ipv4.get("address") or ipv4.get("addresses")
        address = address or interface.get("ip_address") or interface.get("address")
        if isinstance(address, list):
            address = next((item for item in address if isinstance(item, str) and "/" in item), address[0] if address else None)
        if isinstance(address, dict):
            address = address.get("ip_address") or address.get("address")
        if not address:
            continue
        try:
            iface = ipaddress.ip_interface(str(address))
        except ValueError:
            continue
        ip = iface.ip
        if not isinstance(ip, ipaddress.IPv4Address) or ip.is_loopback or ip.is_link_local:
            continue
        network = iface.network
        if network.prefixlen < 24:
            network = ipaddress.ip_network(f"{ip}/24", strict=False)
        if network.num_addresses > MAX_NETWORK_SCAN_HOSTS + 2:
            network = ipaddress.ip_network(f"{ip}/24", strict=False)
        priority = 0 if interface.get("primary") else 1
        candidates.append((priority, str(network)))
    return list(dict.fromkeys(item for _, item in sorted(candidates)))


def _validate_scan_network(value: str | None) -> ipaddress.IPv4Network:
    allowed = _primary_subnets()
    candidate = (value or (allowed[0] if allowed else "")).strip()
    if not candidate:
        raise RuntimeError("Kein lokales IPv4-Netz ermittelbar. Bitte Netz als CIDR angeben, z. B. 192.168.1.0/24")
    try:
        network = ipaddress.ip_network(candidate, strict=False)
    except ValueError as exc:
        raise RuntimeError("Ungültiges IPv4-Netz") from exc
    if not isinstance(network, ipaddress.IPv4Network):
        raise RuntimeError("Derzeit wird nur IPv4-Netzwerkerkennung unterstützt")
    rfc1918 = (
        ipaddress.ip_network("10.0.0.0/8"),
        ipaddress.ip_network("172.16.0.0/12"),
        ipaddress.ip_network("192.168.0.0/16"),
    )
    if not any(network.subnet_of(private_net) for private_net in rfc1918):
        raise RuntimeError("Aus Sicherheitsgründen werden nur RFC1918-LAN-Netze (10/8, 172.16/12, 192.168/16) durchsucht")
    if network.is_loopback or network.is_multicast or network.is_reserved:
        raise RuntimeError("Dieses Netz darf nicht automatisch durchsucht werden")
    if network.num_addresses > MAX_NETWORK_SCAN_HOSTS + 2:
        raise RuntimeError(f"Netz ist zu groß. Maximal {MAX_NETWORK_SCAN_HOSTS} Hosts pro Suchlauf")
    return network


def _tcp_open(host: str, port: int, timeout: float = 0.22) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _discover_network(
    network_value: str | None = None,
    profile_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Find devices using only profile-declared, safe read-only discovery probes."""

    network = _validate_scan_network(network_value)
    requested = set(profile_ids or [])
    profiles = [
        profile
        for profile in _profiles()
        if (profile.discovery.get("method") == "modbus_tcp" or profile.backend.get("type") == "modbus_manager")
        and (not requested or profile.profile_id in requested)
    ]
    # Inventory is independent from the profile payload. Always expose configured
    # Modbus Manager hubs, even if the profile library cannot be loaded. This makes
    # discovery diagnostics useful instead of silently reporting an empty network.
    known_hubs = [h for h in _modbus_manager_inventory() if h.get("host")]
    if not profiles:
        configured = [
            {"host": str(h.get("host")), "port": int(h.get("port") or 502)}
            for h in known_hubs
            if h.get("host")
        ]
        return {
            "network": str(network),
            "ports": sorted({int(x["port"]) for x in configured}),
            "open_endpoints": len(configured),
            "known_modbus_manager_hubs": known_hubs,
            "open_endpoint_list": configured,
            "endpoint_candidates": [],
            "unverified": [],
            "profiles_scanned": [],
            "results": [],
            "read_only": True,
            "profile_payload_available": PAYLOAD.exists(),
            "profile_payload_path": str(PAYLOAD),
        }
    by_port: dict[int, list[Profile]] = {}
    for profile in profiles:
        port = int(profile.discovery.get("port") or profile.backend.get("port") or 502)
        by_port.setdefault(port, []).append(profile)
    # First trust what Home Assistant already knows. A configured Modbus Manager
    # hub is a stronger signal than rediscovering the same endpoint from another container.
    configured_endpoints: set[tuple[str, int]] = set()
    found: list[dict[str, Any]] = []
    for hub in known_hubs:
        try:
            hip = ipaddress.ip_address(str(hub.get("host")))
        except ValueError:
            continue
        endpoint = (str(hip), int(hub.get("port") or 502))
        if hip in network:
            configured_endpoints.add(endpoint)
        for profile in profiles:
            device = _profile_mm_match(profile, hub)
            if not device or profile.backend.get("sharedWithProfile"):
                continue
            found.append({
                "profile_id": profile.profile_id,
                "kind": profile.kind,
                "display_name": profile.display_name,
                "host": str(hub.get("host")),
                "port": int(hub.get("port") or 502),
                "unit": int(device.get("slave_id") or (_split(str(profile.backend.get("unitIds") or "1")) or ["1"])[0]),
                "selected_model": str(device.get("selected_model") or ""),
                "modbus_type": str(hub.get("modbus_type") or profile.backend.get("modbusType") or "tcp"),
                "verified": True,
                "source": "existing_modbus_manager",
                "read_only": True,
                "details": {"entry_id": hub.get("entry_id"), "title": hub.get("title"), "device": device},
            })

    # Scan the remaining LAN as a supplement for not-yet-installed devices.
    tasks = [(str(host), port) for host in network.hosts() for port in by_port if (str(host), port) not in configured_endpoints]
    open_endpoints: list[tuple[str, int]] = list(configured_endpoints)
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_NETWORK_SCAN_WORKERS) as pool:
        future_map = {pool.submit(_tcp_open, host, port): (host, port) for host, port in tasks}
        for future in concurrent.futures.as_completed(future_map):
            host, port = future_map[future]
            try:
                if future.result():
                    open_endpoints.append((host, port))
            except Exception:
                continue
    open_endpoints = sorted(set(open_endpoints))
    unverified: list[dict[str, Any]] = []
    identity_by_endpoint: dict[tuple[str, int, int], dict[str, Any]] = {}
    for host, port in sorted(open_endpoints, key=lambda x: tuple(int(p) for p in x[0].split(".")) + (x[1],)):
        endpoint_profiles = by_port.get(port, [])
        # Generic standard identification is tried once per unit, then reused for all profiles.
        units = sorted({
            int(u)
            for profile in endpoint_profiles
            for u in (_split(str(profile.backend.get("unitIds") or profile.discovery.get("unitIds") or "1")) or ["1"])
            if str(u).isdigit() and 0 <= int(u) <= 247
        })
        for candidate_unit in units:
            try:
                identity_by_endpoint[(host, port, candidate_unit)] = _modbus_device_identification(
                    host, port, candidate_unit, timeout=0.9
                )
            except Exception:
                pass
        for profile in endpoint_profiles:
            if profile.discovery.get("method") != "modbus_tcp":
                profile_units = [int(x) for x in (_split(str(profile.backend.get("unitIds") or "1")) or ["1"])]
                matched_identity = next((
                    identity_by_endpoint.get((host, port, candidate_unit))
                    for candidate_unit in profile_units
                    if identity_by_endpoint.get((host, port, candidate_unit))
                    and _identity_matches_profile(profile, identity_by_endpoint[(host, port, candidate_unit)])
                ), None)
                if matched_identity and not profile.backend.get("sharedWithProfile"):
                    if any(x.get("profile_id") == profile.profile_id and x.get("host") == host and int(x.get("port") or 0) == port for x in found):
                        continue
                    found.append({
                        "profile_id": profile.profile_id,
                        "kind": profile.kind,
                        "display_name": profile.display_name,
                        "host": host,
                        "port": port,
                        "unit": int(matched_identity.get("unit") or profile_units[0]),
                        "selected_model": str(matched_identity.get("model_name") or matched_identity.get("product_name") or ""),
                        "verified": True,
                        "source": "network_modbus_device_identification",
                        "read_only": True,
                        "details": {"identity": matched_identity},
                    })
                    continue
                unverified.append({
                    "profile_id": profile.profile_id,
                    "display_name": profile.display_name,
                    "host": host,
                    "port": port,
                    "backend": profile.backend.get("type"),
                    "template": profile.backend.get("template"),
                    "reason": "modbus_endpoint_reachable_identity_not_unique",
                    "identity": next((identity_by_endpoint.get((host, port, u)) for u in profile_units if identity_by_endpoint.get((host, port, u))), None),
                    "attempts": [],
                })
                continue
            try:
                verified = _verify_modbus(profile.profile_id, host, port, None, timeout=1.0)
            except Exception as exc:
                verified = {
                    "profile_id": profile.profile_id,
                    "host": host,
                    "port": port,
                    "verified": False,
                    "attempts": [{"error": str(exc)}],
                    "read_only": True,
                }
            if not verified.get("verified"):
                unverified.append({
                    "profile_id": profile.profile_id,
                    "display_name": profile.display_name,
                    "host": host,
                    "port": port,
                    "attempts": verified.get("attempts", []),
                })
                continue
            unit = None
            for attempt in verified.get("attempts", []):
                if attempt.get("verified"):
                    unit = attempt.get("unit")
                    break
            identity = identity_by_endpoint.get((host, port, int(unit or 1)))
            details = dict(verified)
            if identity:
                details["identity"] = identity
            found.append({
                "profile_id": profile.profile_id,
                "kind": profile.kind,
                "display_name": profile.display_name,
                "host": host,
                "port": port,
                "unit": unit,
                "selected_model": (identity or {}).get("model_name") or (identity or {}).get("product_name") or "",
                "verified": True,
                "source": "network_modbus",
                "read_only": True,
                "details": details,
            })
    endpoint_candidates: list[dict[str, Any]] = []
    for host, port in sorted(open_endpoints):
        compatible = [
            {
                "profile_id": p.profile_id,
                "kind": p.kind,
                "display_name": p.display_name,
                "backend": p.backend.get("type"),
                "template": p.backend.get("template"),
                "unit": int((_split(str(p.backend.get("unitIds") or p.discovery.get("unitIds") or "1")) or ["1"])[0]),
            }
            for p in by_port.get(port, [])
            if not p.backend.get("sharedWithProfile")
        ]
        endpoint_candidates.append({"host": host, "port": port, "compatible_profiles": compatible})
    return {
        "network": str(network),
        "ports": sorted(by_port),
        "open_endpoints": len(open_endpoints),
        "known_modbus_manager_hubs": known_hubs,
        "open_endpoint_list": [{"host": host, "port": port} for host, port in sorted(open_endpoints)],
        "endpoint_candidates": endpoint_candidates,
        "unverified": unverified,
        "profiles_scanned": [profile.profile_id for profile in profiles],
        "results": found,
        "read_only": True,
    }


def _flow_handlers() -> set[str]:
    result = _core_request("config/config_entries/flow_handlers", timeout=30)
    return {str(item) for item in result} if isinstance(result, list) else set()


def _profile(profile_id: str) -> Profile:
    profile = next((p for p in _profiles() if p.profile_id == profile_id), None)
    if profile is None:
        raise RuntimeError("Unbekanntes Geräteprofil")
    return profile


def _component_files_present(domain: str) -> bool:
    return bool(domain) and (CONFIG_DIR / "custom_components" / domain / "manifest.json").exists()


MODBUS_MANAGER_DOMAIN = "modbus_manager"
MODBUS_MANAGER_REPOSITORY = "https://github.com/TCzerny/ha-modbus-manager"


def _bool_attr(value: Any) -> bool:
    return str(value or "").casefold() in {"1", "true", "yes", "on"}


def _backend_for_profile(profile: Profile) -> dict[str, Any]:
    """Choose the setup backend without duplicating an already working vendor integration."""
    backend = dict(profile.backend or {})
    original_domain = str(profile.installation.get("domain") or "")
    installed = _installed_domains()
    # If this exact logical device already exists in Modbus Manager, reuse it first.
    # Otherwise preserve a working vendor integration instead of creating duplicates.
    if backend.get("type") == "modbus_manager" and _existing_modbus_manager(profile):
        backend["source"] = "existing_modbus_manager"
        return backend
    generic_domains = {"modbus", "mqtt", "rest", "template", "command_line"}
    if original_domain and original_domain in installed and original_domain not in generic_domains:
        return {
            "type": "homeassistant",
            "preferred": False,
            "domain": original_domain,
            "source": "existing_vendor_integration",
        }
    if backend.get("type") and backend.get("type") != "existing" and _bool_attr(backend.get("preferred")):
        backend["source"] = "profile_preferred_backend"
        return backend
    return {
        "type": "homeassistant",
        "preferred": False,
        "domain": original_domain,
        "source": "profile_installation",
    }


def _modbus_manager_inventory() -> list[dict[str, Any]]:
    inventory: list[dict[str, Any]] = []
    for entry in _config_entries():
        if str(entry.get("domain") or "") != MODBUS_MANAGER_DOMAIN:
            continue
        data = entry.get("data") if isinstance(entry.get("data"), dict) else {}
        hub = data.get("hub") if isinstance(data.get("hub"), dict) else {}
        host = str(hub.get("host") or data.get("host") or "").strip()
        try:
            port = int(hub.get("port") or data.get("port") or 502)
        except (TypeError, ValueError):
            port = 502
        devices = data.get("devices") if isinstance(data.get("devices"), list) else []
        logical = [dict(d) for d in devices if isinstance(d, dict)]
        if not logical and data.get("template"):
            logical.append({"template": data.get("template"), "template_key": data.get("template_key"), "prefix": data.get("prefix"), "slave_id": data.get("slave_id", 1), "type": data.get("type") or "device"})
        inventory.append({"entry_id": entry.get("entry_id"), "title": entry.get("title"), "host": host, "port": port, "modbus_type": str(data.get("modbus_type") or hub.get("modbus_type") or "tcp"), "devices": logical})
    return inventory


def _profile_mm_match(profile: Profile, hub: dict[str, Any]) -> dict[str, Any] | None:
    backend = profile.backend or {}
    wanted = {str(backend.get("templateKey") or "").casefold(), str(backend.get("template") or "").casefold()} - {""}
    for device in hub.get("devices", []):
        keys = {str(device.get("template_key") or "").casefold(), str(device.get("template") or "").casefold()} - {""}
        if wanted & keys:
            return device
    shared = str(backend.get("sharedWithProfile") or "")
    if shared:
        parent = next((p for p in _profiles() if p.profile_id == shared), None)
        if parent:
            return _profile_mm_match(parent, hub)
    return None


def _existing_modbus_manager(profile: Profile, facts: dict[str, Any] | None = None) -> dict[str, Any] | None:
    facts = facts or {}
    wanted_host = str(facts.get("host") or "")
    wanted_port = int(facts.get("port") or profile.backend.get("port") or 502)
    for hub in _modbus_manager_inventory():
        if wanted_host and hub.get("host") != wanted_host:
            continue
        if wanted_host and int(hub.get("port") or 502) != wanted_port:
            continue
        device = _profile_mm_match(profile, hub)
        if device:
            return {"hub": hub, "device": device}
    return None


def _modbus_manager_template_status(backend: dict[str, Any]) -> dict[str, Any]:
    key = str(backend.get("templateKey") or "").strip()
    if not key:
        return {"available": False, "source": "missing_key"}
    candidates = [
        CONFIG_DIR / "custom_components" / MODBUS_MANAGER_DOMAIN / "device_templates" / f"{key}.yaml",
        CONFIG_DIR / "custom_components" / MODBUS_MANAGER_DOMAIN / "device_templates" / f"{key}.yml",
        CONFIG_DIR / "modbus_manager" / "templates" / f"{key}.yaml",
        CONFIG_DIR / "modbus_manager" / "templates" / f"{key}.yml",
    ]
    for path in candidates:
        if path.exists():
            return {"available": True, "source": "builtin" if "device_templates" in str(path) else "custom", "path": str(path)}
    bundled = Path("/opt/pv_manager/modbus_templates") / f"{key}.yaml"
    if bundled.exists():
        return {"available": False, "source": "bundled", "bundled": str(bundled)}
    return {"available": False, "source": "not_found", "template_key": key}


def _ensure_modbus_manager_template(backend: dict[str, Any]) -> dict[str, Any]:
    status = _modbus_manager_template_status(backend)
    if status.get("available"):
        return status
    if status.get("bundled"):
        target_dir = CONFIG_DIR / "modbus_manager" / "templates"
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / Path(str(status["bundled"])).name
        shutil.copy2(str(status["bundled"]), target)
        return {"available": True, "source": "pv_manager_custom", "path": str(target), "restart_required": True}
    return status


_community_install_lock = threading.Lock()


def _prepare_custom_dependency(repository: str, domain: str, approval: str = "") -> dict[str, Any]:
    with _community_install_lock:
        if _component_files_present(domain):
            return {"action": "files_present_restart_needed", "ready": False, "restart_required": True}
        try:
            result = prepare_repository(repository, domain, approval, _ha_ws_result)
        except StoreCommandError as exc:
            hint = {
                "unauthorized": "Für diese Aktion werden Administratorrechte benötigt.",
                "warning_not_accepted": "Öffne den Marketplace in Home Assistant und bestätige dort den Einrichtungshinweis.",
                "github_not_connected": "Verbinde den Marketplace in Home Assistant mit GitHub.",
                "github_rate_limited": "Das GitHub-Abfragelimit ist erreicht. Versuche es später erneut.",
                "not_loaded": "Öffne den Community-Katalog in Home Assistant und schließe die Einrichtung ab.",
            }.get(exc.code)
            raise RuntimeError(hint or f"Home Assistant meldet ({exc.code}): {exc}") from exc
        if result is None:
            if approval or {"marketplace", "hacs"}.intersection(_installed_domains()):
                raise RuntimeError("Der eingerichtete Community-Katalog ist nicht erreichbar. Prüfe HACS oder Marketplace in Home Assistant.")
            if not _options().get("allow_direct_custom_component_install", True):
                raise RuntimeError("Öffne HACS oder Marketplace in Home Assistant, schließe die Einrichtung ab und versuche es erneut.")
            return {"action": "installed_custom_component", "ready": False, "restart_required": True,
                    "install": _install_custom_component(repository, domain)}
        if result.get("restart_required") and not _component_files_present(domain):
            raise RuntimeError(f"Der Katalog meldet die Installation, aber die Dateien für {domain} fehlen noch. Bitte erneut prüfen.")
        return result


def _prepare_modbus_manager(profile: Profile, backend: dict[str, Any], approval: str = "") -> dict[str, Any]:
    domain = str(backend.get("domain") or MODBUS_MANAGER_DOMAIN)
    handlers = _flow_handlers()
    if domain in handlers:
        template = _ensure_modbus_manager_template(backend)
        if not template.get("available"):
            return {"profile_id": profile.profile_id, "domain": domain, "backend": "modbus_manager", "template": backend.get("template"), "ready": False, "restart_required": False, "manual_required": True, "action": "modbus_manager_template_missing", "template_status": template, "message": "Modbus Manager ist installiert, aber das benötigte Template fehlt."}
        return {"profile_id": profile.profile_id, "domain": domain, "backend": "modbus_manager", "template": backend.get("template"), "ready": not bool(template.get("restart_required")), "restart_required": bool(template.get("restart_required")), "action": "modbus_manager_available", "template_status": template, "configured": bool(_existing_modbus_manager(profile))}
    if _component_files_present(domain):
        return {
            "profile_id": profile.profile_id,
            "domain": domain,
            "backend": "modbus_manager",
            "template": backend.get("template"),
            "ready": False,
            "restart_required": True,
            "action": "modbus_manager_files_present_restart_needed",
        }
    result = _prepare_custom_dependency(str(backend.get("repository") or MODBUS_MANAGER_REPOSITORY), domain, approval)
    return {"profile_id": profile.profile_id, "domain": domain, "backend": "modbus_manager",
            "template": backend.get("template"), **result}


def _prepare_profile(profile_id: str, approval: str = "") -> dict[str, Any]:
    """Ensure a profile's software dependency is available before config flow setup."""

    profile = _profile(profile_id)
    backend = _backend_for_profile(profile)
    if backend.get("type") == "modbus_manager" and backend.get("sharedWithProfile"):
        parent = str(backend.get("sharedWithProfile"))
        return {
            "profile_id": profile_id,
            "domain": str(backend.get("domain") or MODBUS_MANAGER_DOMAIN),
            "backend": "modbus_manager",
            "ready": True,
            "restart_required": False,
            "action": "shared_backend_parent",
            "shared_with_profile": parent,
            "message": f"Dieses Gerät wird über das Modbus-Manager-Hub des Profils {parent} angelegt.",
        }
    if backend.get("type") == "modbus_manager":
        return _prepare_modbus_manager(profile, backend, approval)
    installation = profile.installation
    method = str(installation.get("method") or "existing")
    domain = str(backend.get("domain") or installation.get("domain") or "")
    handlers = _flow_handlers()
    if domain and domain in handlers:
        return {"profile_id": profile_id, "domain": domain, "ready": True, "restart_required": False, "action": "already_available"}
    if method == "core":
        if not domain:
            return {
                "profile_id": profile_id,
                "domain": domain,
                "ready": False,
                "restart_required": False,
                "action": "core_without_domain",
                "manual_required": True,
            }
        return {
            "profile_id": profile_id,
            "domain": domain,
            "ready": domain in handlers,
            "restart_required": False,
            "action": "core" if domain in handlers else "core_no_config_flow",
            "manual_required": domain not in handlers,
        }
    if method == "hacs":
        if not domain:
            raise RuntimeError("Profil enthält keine Home-Assistant-Domain")
        # A previous setup run or HACS itself may already have staged the files.
        # Do not overwrite them merely because Home Assistant has not restarted yet.
        if _component_files_present(domain):
            return {
                "profile_id": profile_id,
                "domain": domain,
                "ready": False,
                "restart_required": True,
                "action": "files_present_restart_needed",
            }
        return {"profile_id": profile_id, "domain": domain, **_prepare_custom_dependency(
            str(installation.get("repository") or ""), domain, approval)}
    if method == "addon":
        repository = str(installation.get("addonRepository") or "")
        slug = str(installation.get("addonSlug") or "")
        result = _install_addon(repository, slug, profile.display_name)
        return {"profile_id": profile_id, "domain": domain, "ready": bool(domain and domain in handlers), "restart_required": False, "action": "installed_addon", "install": result}
    if method in {"existing", "manual"}:
        return {"profile_id": profile_id, "domain": domain, "ready": bool(domain and domain in handlers), "restart_required": False, "action": method, "manual_required": True}
    raise RuntimeError(f"Nicht unterstützte Installationsmethode: {method}")


def _flatten_form_schema(schema: Any) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    if not isinstance(schema, list):
        return result
    for field in schema:
        if not isinstance(field, dict):
            continue
        if field.get("type") in {"grid", "expandable", "optional_actions"} and isinstance(field.get("schema"), list):
            result.extend(_flatten_form_schema(field["schema"]))
        elif field.get("name"):
            result.append(field)
    return result


def _fact_values(facts: dict[str, Any]) -> dict[str, Any]:
    clean: dict[str, Any] = {}
    for key in ("host", "port", "unit", "name", "template", "template_key", "connection_type", "modbus_type", "selected_model", "prefix"):
        value = facts.get(key)
        if value not in (None, ""):
            clean[key] = value
    return clean


def _setup_candidates(profile: Profile) -> tuple[dict[str, Any], dict[str, str]]:
    constants: dict[str, Any] = {}
    source_by_field: dict[str, str] = {}
    for rule in profile.setup.get("fields", []):
        names = _split(str(rule.get("names") or rule.get("name") or ""))
        source = str(rule.get("source") or "").strip()
        if "value" in rule:
            for name in names:
                constants[name.casefold()] = rule.get("value")
        elif source:
            for name in names:
                source_by_field[name.casefold()] = source
    return constants, source_by_field


_USER_CHOICE_FIELDS = {
    "selected_model", "battery_config", "meter_type", "wallbox_connected",
    "firmware_version", "battery_template", "selected_battery_model",
}

_GENERIC_FIELD_SOURCES: dict[str, str] = {
    "host": "host", "hostname": "host", "ip": "host", "ip_address": "host", "address": "host",
    "modbus_host": "host", "inverter_ip": "host", "device_host": "host",
    "port": "port", "modbus_port": "port", "tcp_port": "port",
    "unit": "unit", "unit_id": "unit", "slave": "unit", "slave_id": "unit", "modbus_id": "unit", "modbus_unit": "unit",
    "name": "name", "device_name": "name",
    "template": "template", "template_name": "template",
    "connection_type": "connection_type", "transport_type": "connection_type",
    "modbus_type": "modbus_type", "protocol": "modbus_type",
    "selected_model": "selected_model", "model": "selected_model", "prefix": "prefix",
}


def _coerce_flow_value(field: dict[str, Any], value: Any) -> Any:
    field_type = str(field.get("type") or "")
    if field_type in {"integer", "float"}:
        try:
            return int(value) if field_type == "integer" else float(value)
        except (TypeError, ValueError):
            return value
    if field_type == "boolean" and not isinstance(value, bool):
        return str(value).casefold() in {"1", "true", "yes", "on"}
    return value


def _flow_suggestions(profile: Profile, flow: dict[str, Any], facts: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    constants, explicit_sources = _setup_candidates(profile)
    facts = _fact_values(facts)
    suggested: dict[str, Any] = {}
    missing: list[str] = []
    for field in _flatten_form_schema(flow.get("data_schema")):
        name = str(field.get("name") or "")
        key = name.casefold()
        value = None
        has_value = False
        if key in constants:
            value, has_value = constants[key], True
        else:
            source = explicit_sources.get(key) or _GENERIC_FIELD_SOURCES.get(key)
            if source and source in facts:
                value, has_value = facts[source], True
        if not has_value:
            # Defaults for model/battery/feature choices are not evidence. Stop and ask the
            # user instead of silently choosing the first supported model.
            if key in _USER_CHOICE_FIELDS:
                if field.get("required"):
                    missing.append(name)
                continue
            description = field.get("description")
            if isinstance(description, dict) and description.get("suggested_value") not in (None, ""):
                value, has_value = description.get("suggested_value"), True
            elif field.get("default") not in (None, ""):
                value, has_value = field.get("default"), True
        if has_value:
            suggested[name] = _coerce_flow_value(field, value)
        elif field.get("required"):
            missing.append(name)
    return suggested, missing


def _enrich_flow(profile: Profile, flow: dict[str, Any], facts: dict[str, Any]) -> dict[str, Any]:
    result = dict(flow)
    if result.get("type") == "form":
        suggested, missing = _flow_suggestions(profile, result, facts)
        result["suggested_input"] = suggested
        result["missing_required"] = missing
    return result


def _continue_flow_automatically(profile: Profile, flow: dict[str, Any], facts: dict[str, Any]) -> dict[str, Any]:
    """Advance safe config-flow forms while every required input is known/defaulted."""

    current = flow
    for _ in range(CONFIG_FLOW_MAX_STEPS):
        current = _enrich_flow(profile, current, facts)
        if current.get("type") != "form":
            return current
        missing = current.get("missing_required") or []
        if missing:
            return current
        schema = _flatten_form_schema(current.get("data_schema"))
        suggested = current.get("suggested_input") or {}
        # If a form contains editable fields we do not know and they have no default,
        # leave it to the user even when those fields are optional. This avoids silently
        # making choices for credentials or feature toggles.
        unknown_editable = [
            str(field.get("name")) for field in schema
            if str(field.get("name")) not in suggested
            and field.get("type") not in {"constant", "divider"}
        ]
        if unknown_editable:
            return current
        flow_id = str(current.get("flow_id") or "")
        if not flow_id:
            return current
        current = _core_request(
            f"config/config_entries/flow/{flow_id}",
            "POST",
            suggested,
            timeout=90,
        )
    raise RuntimeError("Config-Flow hat zu viele automatische Schritte erzeugt")


def _start_profile_flow(profile_id: str, facts: dict[str, Any]) -> dict[str, Any]:
    profile = _profile(profile_id)
    backend = _backend_for_profile(profile)
    domain = str(backend.get("domain") or profile.installation.get("domain") or "")
    if backend.get("type") == "modbus_manager":
        existing = _existing_modbus_manager(profile, facts)
        if existing:
            hub = existing["hub"]
            return {"type": "create_entry", "title": hub.get("title") or profile.display_name, "already_configured": True, "source": "existing_modbus_manager", "entry_id": hub.get("entry_id"), "host": hub.get("host"), "port": hub.get("port"), "message": "Gerät ist bereits im Modbus Manager eingerichtet und wird wiederverwendet."}
    if backend.get("type") == "modbus_manager" and backend.get("sharedWithProfile"):
        raise RuntimeError("Dieser Speicher wird innerhalb des Modbus-Manager-Flows des zugehörigen Wechselrichters eingerichtet. Bitte dort die Batterie auswählen.")
    if backend.get("type") == "modbus_manager":
        facts = dict(facts or {})
        facts.setdefault("template", backend.get("template"))
        facts.setdefault("template_key", backend.get("templateKey"))
        facts.setdefault("port", int(backend.get("port") or 502))
        units = _split(str(backend.get("unitIds") or "1"))
        if units:
            facts.setdefault("unit", int(units[0]))
        facts.setdefault("modbus_type", str(backend.get("modbusType") or "tcp"))
        facts.setdefault("connection_type", "LAN")
    if not domain:
        raise RuntimeError("Für dieses Profil ist keine HA-Integrations-Domain hinterlegt")
    if domain not in _flow_handlers():
        raise RuntimeError(f"Integration {domain} ist noch nicht als Config-Flow verfügbar. Home Assistant ggf. neu starten.")
    flow = _core_request("config/config_entries/flow", "POST", {"handler": domain}, timeout=90)
    return _continue_flow_automatically(profile, flow, facts)


def _submit_profile_flow(profile_id: str, flow_id: str, user_input: dict[str, Any], facts: dict[str, Any]) -> dict[str, Any]:
    profile = _profile(profile_id)
    backend = _backend_for_profile(profile)
    facts = dict(facts or {})
    if backend.get("type") == "modbus_manager":
        facts.setdefault("template", backend.get("template"))
        facts.setdefault("template_key", backend.get("templateKey"))
        facts.setdefault("port", int(backend.get("port") or 502))
        units = _split(str(backend.get("unitIds") or "1"))
        if units:
            facts.setdefault("unit", int(units[0]))
        facts.setdefault("modbus_type", str(backend.get("modbusType") or "tcp"))
        facts.setdefault("connection_type", "LAN")
    flow = _core_request(f"config/config_entries/flow/{flow_id}", "POST", user_input, timeout=90)
    return _continue_flow_automatically(profile, flow, facts)


def _store_add_repository(url: str) -> None:
    repositories = _api("/store/repositories")
    if any((repo.get("source") == url or repo.get("url") == url) for repo in repositories or []):
        return
    _api("/store/repositories", "POST", {"repository": url}, timeout=60)
    _api("/store/reload", "POST", {}, timeout=60)


def _store_addons() -> list[dict[str, Any]]:
    data = _api("/store/addons")
    if isinstance(data, dict):
        data = data.get("addons", [])
    return data if isinstance(data, list) else []


def _find_addon(repository: str, slug_hint: str, name_hint: str) -> dict[str, Any] | None:
    for addon in _store_addons():
        slug = str(addon.get("slug") or "")
        name = str(addon.get("name") or "")
        repo = str(addon.get("repository") or "")
        if repo == repository or slug == slug_hint or slug.endswith("_" + slug_hint) or name_hint.casefold() in name.casefold():
            return addon
    return None


def _install_addon(repository: str, slug_hint: str, name_hint: str) -> dict[str, Any]:
    _store_add_repository(repository)
    addon = _find_addon(repository, slug_hint, name_hint)
    if addon is None:
        _api("/store/reload", "POST", {}, timeout=60)
        addon = _find_addon(repository, slug_hint, name_hint)
    if addon is None:
        raise RuntimeError(f"App in repository {repository} not found")
    slug = str(addon["slug"])
    if not addon.get("installed"):
        _api(f"/store/addons/{slug}/install", "POST", {"background": False}, timeout=600)
    info = _api(f"/addons/{slug}")
    if str(info.get("state")) != "started":
        _api(f"/addons/{slug}/start", "POST", {}, timeout=120)
    return {"slug": slug, "name": addon.get("name"), "repository": repository}


def _backup_dir(target: Path) -> Path | None:
    if not target.exists():
        return None
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = STATE_DIR / "backups" / stamp / target.name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(target, dest)
    return dest


def _backup_dir_at(target: Path, stamp: str, category: str) -> Path | None:
    """Back up a directory into a shared transaction timestamp."""
    if not target.exists():
        return None
    dest = STATE_DIR / "backups" / stamp / category / target.name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(target, dest)
    return dest



def _replace_tree(source: Path, target: Path) -> None:
    """Atomically replace a directory on the same filesystem."""
    if not source.is_dir():
        raise RuntimeError(f"Quellordner fehlt: {source}")
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = target.with_name(target.name + f".pvsetup-new-{os.getpid()}")
    old = target.with_name(target.name + f".pvsetup-old-{os.getpid()}")
    for path in (staging, old):
        if path.exists():
            shutil.rmtree(path)
    shutil.copytree(source, staging)
    if target.exists():
        target.rename(old)
    try:
        staging.rename(target)
    except Exception:
        if target.exists():
            shutil.rmtree(target)
        if old.exists():
            old.rename(target)
        raise
    else:
        if old.exists():
            shutil.rmtree(old)


def _yaml_scalar(text: str, key: str) -> str:
    match = re.search(rf"(?m)^\s*{re.escape(key)}\s*:\s*[\"']?([^\"'\s#]+)", text)
    return match.group(1).strip() if match else ""


def _restore_component(domain: str) -> dict[str, Any]:
    if not re.fullmatch(r"[a-z0-9_]+", domain):
        raise RuntimeError("Ungültige Integrations-Domain")
    backup_root = STATE_DIR / "backups"
    candidates = [stamp / prefix / domain
                  for stamp in sorted(backup_root.glob("*"), reverse=True)
                  for prefix in ("component", "custom_components", "")]
    source = next((candidate for candidate in candidates if candidate.is_dir()), None)
    if source is None:
        raise RuntimeError(f"Kein Backup für {domain} gefunden")
    target = CONFIG_DIR / "custom_components" / domain
    staging = target.with_name(target.name + ".pvsetup-restore")
    if staging.exists():
        shutil.rmtree(staging)
    shutil.copytree(source, staging)
    if target.exists():
        shutil.rmtree(target)
    staging.rename(target)
    frontend = _publish_pv_manager_frontend(target) if domain == "pv_manager" else None
    return {
        "domain": domain,
        "restored_from": str(source),
        "target": str(target),
        "frontend": frontend,
    }


def _publish_pv_manager_frontend(component_root: Path) -> str:
    """Publish dashboard JS to /config/www before Home Assistant restarts."""

    source = component_root / "frontend" / "pv-manager-cards.js"
    if not source.is_file():
        raise RuntimeError("PV-Manager-Frontend-Bundle fehlt")
    version = json.loads((component_root / "manifest.json").read_text())["version"]
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", version):
        raise RuntimeError("Ungültige Frontend-Version")
    bundle = PUBLIC_FRONTEND_BUNDLE.parent / ("pv-manager-cards-v" + version.replace(".", "") + ".js")
    bundle.parent.mkdir(parents=True, exist_ok=True)
    temporary = bundle.with_name(bundle.name + ".new")
    shutil.copy2(source, temporary)
    os.replace(temporary, bundle)
    # Keep the shared UI-kit import available before the Core restarts.
    locale_source = component_root / "frontend" / "pv-manager-i18n.js"
    if not locale_source.is_file():
        raise RuntimeError("PV-Manager UI-Sprachdatei fehlt")
    locale_bundle = bundle.parent / locale_source.name
    locale_tmp = locale_bundle.with_name(locale_bundle.name + ".new")
    shutil.copy2(locale_source, locale_tmp)
    os.replace(locale_tmp, locale_bundle)
    shared_source = component_root / "frontend" / "pv-manager-ui-kit.js"
    if not shared_source.is_file():
        raise RuntimeError("PV-Manager gemeinsames UI-Modul fehlt")
    shared_bundle = bundle.parent / shared_source.name
    shared_tmp = shared_bundle.with_name(shared_bundle.name + ".new")
    shutil.copy2(shared_source, shared_tmp)
    os.replace(shared_tmp, shared_bundle)
    asset_source = component_root / "frontend" / "assets"
    public_assets = PUBLIC_FRONTEND_BUNDLE.parent / "assets"
    if asset_source.is_dir():
        public_assets.mkdir(parents=True, exist_ok=True)
        for asset in asset_source.iterdir():
            if not asset.is_file():
                continue
            asset_tmp = public_assets / (asset.name + ".new")
            shutil.copy2(asset, asset_tmp)
            os.replace(asset_tmp, public_assets / asset.name)
    return str(bundle)


def _safe_copy_component(source: Path, domain: str) -> dict[str, Any]:
    manifest = source / "manifest.json"
    if not manifest.exists():
        raise RuntimeError(f"No manifest.json for {domain}")
    target = CONFIG_DIR / "custom_components" / domain
    target.parent.mkdir(parents=True, exist_ok=True)
    backup = _backup_dir(target)
    staging = target.with_name(target.name + ".pvsetup-new")
    if staging.exists():
        shutil.rmtree(staging)
    shutil.copytree(source, staging)
    if target.exists():
        shutil.rmtree(target)
    staging.rename(target)
    frontend = _publish_pv_manager_frontend(target) if domain == "pv_manager" else None
    return {
        "domain": domain,
        "target": str(target),
        "backup": str(backup) if backup else None,
        "frontend": frontend,
    }


def _install_pv_manager_payload() -> dict[str, Any]:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    with (STATE_DIR / "install.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _install_verified_payload()


def _install_verified_payload() -> dict[str, Any]:
    if TOKEN:
        own = _api("/addons/self/info")["slug"]
        inventory = _api("/addons")["addons"]
        if any(app.get("slug") != own and str(app.get("slug", "")).endswith("_pv_manager_setup")
               and app.get("state") in {"started", "starting"} for app in inventory):
            raise RuntimeError("Anderen Setup Assistant stoppen / Stop the other Setup Assistant")
    expected = PAYLOAD.with_suffix(".sha256").read_text().strip()
    if hashlib.sha256(PAYLOAD.read_bytes()).hexdigest() != expected:
        raise RuntimeError("Paket beschädigt / Package damaged")
    component = CONFIG_DIR / "custom_components" / "pv_manager"
    frontend = PUBLIC_FRONTEND_BUNDLE.parent
    journal = STATE_DIR / "install-transaction.json"
    targets = {"component": component, "frontend": frontend}

    def rollback(saved):
        for key, target in targets.items():
            copy = saved[key]
            if copy and not Path(copy).is_dir():
                raise RuntimeError("Sicherung fehlt / Backup missing")
            if copy:
                _replace_tree(Path(copy), target)
            elif target.exists():
                shutil.rmtree(target)
        journal.unlink()

    if journal.exists():
        rollback(json.loads(journal.read_text()))
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        with zipfile.ZipFile(PAYLOAD) as archive:
            extract_archive(archive, root, maximum_bytes=MAX_UPLOAD_UNCOMPRESSED)
        source = root / "custom_components" / "pv_manager"
        manifest = json.loads((source / "manifest.json").read_text())
        if manifest.get("domain") != "pv_manager" or manifest.get("version") != PAYLOAD_VERSION:
            raise RuntimeError("Paketversion prüfen / Check package version")
        installed = _json_load(component / "manifest.json", {}).get("version")
        if installed and _version_tuple(installed) > _version_tuple(PAYLOAD_VERSION):
            raise RuntimeError("App zuerst aktualisieren / Update the app first")
        if installed == PAYLOAD_VERSION and _tree_signature(source) == _tree_signature(component):
            installed_files = {item.name: item for item in (source / "frontend").glob("*.js")}
            card_name = "pv-manager-cards-v" + PAYLOAD_VERSION.replace(".", "") + ".js"
            expected_files = [(installed_files["pv-manager-cards.js"], frontend / card_name)]
            expected_files.extend((installed_files[name], frontend / name) for name in
                                  ("pv-manager-ui-kit.js", "pv-manager-i18n.js"))
            expected_files.extend((item, frontend / "assets" / item.name)
                                  for item in (source / "frontend/assets").glob("*") if item.is_file())
            if all(b.is_file() and a.read_bytes() == b.read_bytes() for a, b in expected_files):
                return {"version": installed, "target": str(component), "already_installed": True}
        if TOKEN and installed and installed != PAYLOAD_VERSION:
            # Include Core-managed configuration, learned history and dashboards
            # before a different version can migrate their storage on restart.
            backup = _api("/backups/new/partial", "POST", {
                "name": f"PV Manager {installed} → {PAYLOAD_VERSION}",
                "homeassistant": True,
                "background": False,
            }, timeout=3600)
            if not backup.get("slug"):
                raise RuntimeError("HA-Sicherung nicht bestätigt / HA backup not confirmed")
            _save_state({"last_core_backup": backup["slug"]})
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        copies = {}
        for key, target in targets.items():
            backup = _backup_dir_at(target, stamp, key)
            copies[key] = str(backup) if backup else None
        _atomic_json_write(journal, copies)
        try:
            _replace_tree(source, component)
            bundle = _publish_pv_manager_frontend(component)
        except Exception:
            rollback(copies)
            raise
        journal.unlink()
        return {"version": PAYLOAD_VERSION, "target": str(component),
                "frontend": bundle, "backup": copies["component"]}


def _tree_signature(root: Path) -> dict[str, str]:
    """Return deterministic SHA-256 signatures for all regular files below root."""
    result: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative_path = path.relative_to(root)
        # Runtime/build caches are not part of the integration payload. They can
        # be created merely by importing modules and must never make an otherwise
        # identical bundle fail the outer-vs-embedded consistency check.
        if "__pycache__" in relative_path.parts or path.suffix in {".pyc", ".pyo"}:
            continue
        if any(part in {".pytest_cache", ".mypy_cache", ".ruff_cache"} for part in relative_path.parts):
            continue
        relative = relative_path.as_posix()
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        result[relative] = digest.hexdigest()
    return result


def _install_uploaded_pv_manager_zip(archive: bytes, filename: str = "upload.zip") -> dict[str, Any]:
    """Install a complete PV Manager bundle: integration AND Setup Assistant.

    The uploaded package is deliberately treated as one transaction so the two
    programs cannot silently drift apart. After files are staged, the request
    handler schedules Core restart + local Setup Assistant rebuild.
    """

    if not archive:
        raise RuntimeError("Leere Upload-Datei")
    if len(archive) > MAX_UPLOAD:
        raise RuntimeError("Upload überschreitet 50 MB")
    stream = io.BytesIO(archive)
    if not zipfile.is_zipfile(stream):
        raise RuntimeError("Die hochgeladene Datei ist kein gültiges ZIP-Archiv")
    stream.seek(0)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        with zipfile.ZipFile(stream) as zf:
            extract_archive(zf, root, maximum_bytes=MAX_UPLOAD_UNCOMPRESSED)

        manifests = list(root.glob("**/custom_components/pv_manager/manifest.json"))
        setup_configs = list(root.glob("**/pv_manager_setup/config.yaml"))
        if len(manifests) != 1:
            raise RuntimeError("Update-ZIP muss genau ein custom_components/pv_manager/manifest.json enthalten")
        if len(setup_configs) != 1:
            raise RuntimeError("Update-ZIP muss genau einen pv_manager_setup/config.yaml enthalten – beide Programme werden gemeinsam aktualisiert")

        manifest_path = manifests[0]
        setup_config = setup_configs[0]
        setup_source = setup_config.parent
        try:
            manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError("PV-Manager manifest.json ist ungültig") from exc
        if manifest_data.get("domain") != "pv_manager":
            raise RuntimeError("Update-ZIP enthält nicht die PV-Manager-Integration")
        version = str(manifest_data.get("version") or "unbekannt")
        installed_manifest = _json_load(CONFIG_DIR / "custom_components" / "pv_manager" / "manifest.json", {})
        installed_version = (
            str(installed_manifest.get("version") or "") if isinstance(installed_manifest, dict) else ""
        )
        if installed_version and _version_tuple(version) < _version_tuple(installed_version):
            raise RuntimeError(
                f"Update-ZIP {version} ist älter als die installierte PV-Manager-Version "
                f"{installed_version}; Downgrade wird ohne expliziten Migrationspfad verweigert"
            )

        setup_text = setup_config.read_text(encoding="utf-8")
        setup_slug = _yaml_scalar(setup_text, "slug")
        setup_version = _yaml_scalar(setup_text, "version")
        if setup_slug != "pv_manager_setup":
            raise RuntimeError("Update-ZIP enthält keinen gültigen PV Manager Setup Assistant")
        if not setup_version:
            raise RuntimeError("Setup-Assistant-Version fehlt im Update-ZIP")
        if setup_version != version:
            raise RuntimeError(
                f"Versionskonflikt im Update-ZIP: PV Manager {version}, "
                f"Setup Assistant {setup_version}"
            )

        bundled_payload = setup_source / "rootfs" / "opt" / "pv_manager" / "pv_manager_payload.zip"
        if not bundled_payload.is_file():
            raise RuntimeError("Setup Assistant enthält keinen gebündelten PV-Manager-Payload")
        try:
            with zipfile.ZipFile(bundled_payload) as bundled_zip:
                validate_archive(bundled_zip, root / "nested_validation",
                                 maximum_bytes=MAX_UPLOAD_UNCOMPRESSED)
                nested_manifest = json.loads(
                    bundled_zip.read("custom_components/pv_manager/manifest.json")
                )
        except (KeyError, OSError, zipfile.BadZipFile, json.JSONDecodeError) as exc:
            raise RuntimeError("Gebündelter PV-Manager-Payload im Setup Assistant ist ungültig") from exc
        nested_version = str(nested_manifest.get("version") or "")
        if nested_manifest.get("domain") != "pv_manager" or nested_version != version:
            raise RuntimeError(
                "Gebündelter PV-Manager-Payload passt nicht zur Bundle-Version: "
                f"erwartet {version}, gefunden {nested_version or 'unbekannt'}"
            )

        with tempfile.TemporaryDirectory() as nested_tmp:
            nested_root = Path(nested_tmp)
            with zipfile.ZipFile(bundled_payload) as bundled_zip:
                extract_archive(bundled_zip, nested_root,
                                maximum_bytes=MAX_UPLOAD_UNCOMPRESSED)
            nested_component = nested_root / "custom_components" / "pv_manager"
            outer_component = manifest_path.parent
            if _tree_signature(nested_component) != _tree_signature(outer_component):
                raise RuntimeError(
                    "Setup-Assistant-Payload und äußerer PV Manager sind nicht bytegleich; "
                    "Bundle wird nicht installiert"
                )

        for required in ("Dockerfile", "app/server.py", "app/index.html"):
            if not (setup_source / required).is_file():
                raise RuntimeError(f"Setup Assistant ist unvollständig: {required} fehlt")

        raise RuntimeError("App Store verwenden / Use the app store")


def _version_tuple(value: str) -> tuple[int, ...]:
    numbers = re.findall(r"\d+", str(value or ""))
    return tuple(int(number) for number in numbers[:4]) or (0,)


def _download_bytes(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": f"PV-Manager-Setup-Assistant/{ASSISTANT_VERSION}"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        length = int(resp.headers.get("Content-Length") or 0)
        if length and length > MAX_DOWNLOAD:
            raise RuntimeError("Repository archive is unexpectedly large")
        data = resp.read(MAX_DOWNLOAD + 1)
    if len(data) > MAX_DOWNLOAD:
        raise RuntimeError("Repository archive exceeds size limit")
    return data


def _install_custom_component(repository: str, domain: str) -> dict[str, Any]:
    if not re.fullmatch(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/?", repository):
        raise RuntimeError("Only canonical github.com repositories are accepted")
    repo = repository.rstrip("/")
    errors = []
    archive = None
    for branch in ("main", "master"):
        try:
            archive = _download_bytes(f"{repo}/archive/refs/heads/{branch}.zip")
            break
        except Exception as exc:
            errors.append(str(exc))
    if archive is None:
        raise RuntimeError("Could not download integration repository: " + "; ".join(errors))
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        with zipfile.ZipFile(io.BytesIO(archive)) as zf:
            extract_archive(zf, root, maximum_bytes=MAX_UPLOAD_UNCOMPRESSED)
        source = component_source(root, domain)
        result = _safe_copy_component(source, domain)
        result["repository"] = repository
        result["managed_by"] = "pv_manager_setup"
        return result


def _modbus_device_identification(host: str, port: int, unit: int, timeout: float = 1.2) -> dict[str, Any]:
    """Read standard Modbus Device Identification (FC 43 / MEI 14), read-only."""
    transaction = int(time.time() * 1000) & 0xFFFF
    # ReadDeviceIdCode=1 (basic), ObjectId=0 (VendorName first).
    pdu = bytes((0x2B, 0x0E, 0x01, 0x00))
    packet = struct.pack(">HHHB", transaction, 0, len(pdu) + 1, unit) + pdu
    with socket.create_connection((host, port), timeout=timeout) as sock:
        sock.settimeout(timeout)
        sock.sendall(packet)
        header = b""
        while len(header) < 7:
            chunk = sock.recv(7 - len(header))
            if not chunk:
                raise RuntimeError("Modbus connection closed during device identification")
            header += chunk
        tid, protocol, length, response_unit = struct.unpack(">HHHB", header)
        if tid != transaction or protocol != 0 or response_unit != unit:
            raise RuntimeError("Unexpected Modbus device-identification header")
        body = b""
        expected = length - 1
        while len(body) < expected:
            chunk = sock.recv(expected - len(body))
            if not chunk:
                break
            body += chunk
    if not body:
        raise RuntimeError("Empty Modbus device-identification response")
    if body[0] & 0x80:
        code = body[1] if len(body) > 1 else -1
        raise RuntimeError(f"Modbus device identification exception {code}")
    if len(body) < 7 or body[0] != 0x2B or body[1] != 0x0E:
        raise RuntimeError("Device does not support standard Modbus identification")
    num_objects = body[6]
    pos = 7
    objects: dict[int, str] = {}
    for _ in range(num_objects):
        if pos + 2 > len(body):
            break
        obj_id = body[pos]
        obj_len = body[pos + 1]
        pos += 2
        raw = body[pos:pos + obj_len]
        pos += obj_len
        objects[obj_id] = raw.decode("utf-8", errors="ignore").strip("\x00 ")
    return {
        "unit": unit,
        "vendor": objects.get(0, ""),
        "product_code": objects.get(1, ""),
        "revision": objects.get(2, ""),
        "vendor_url": objects.get(3, ""),
        "product_name": objects.get(4, ""),
        "model_name": objects.get(5, ""),
        "user_application_name": objects.get(6, ""),
        "objects": objects,
        "read_only": True,
        "function_code": "43/14",
    }


def _identity_matches_profile(profile: Profile, identity: dict[str, Any]) -> bool:
    values = [
        str(identity.get(key) or "").strip()
        for key in ("vendor", "product_code", "product_name", "model_name", "user_application_name")
        if str(identity.get(key) or "").strip()
    ]
    if not values:
        return False
    text = " ".join(values)
    manufacturer_hit = any(
        fnmatch.fnmatch(value.casefold(), pattern.casefold())
        or pattern.casefold() in value.casefold()
        for value in values for pattern in profile.manufacturers if pattern
    )
    model_hit = any(
        fnmatch.fnmatch(value.casefold(), pattern.casefold())
        for value in values for pattern in profile.models if pattern
    )
    if profile.models:
        return manufacturer_hit and model_hit
    return manufacturer_hit


def _modbus_request(host: str, port: int, unit: int, function: str, address: int, count: int, timeout: float = 3.0) -> bytes:
    function_code = 4 if function == "input" else 3
    transaction = int(time.time() * 1000) & 0xFFFF
    pdu = struct.pack(">BHH", function_code, address, count)
    packet = struct.pack(">HHHB", transaction, 0, len(pdu) + 1, unit) + pdu
    with socket.create_connection((host, port), timeout=timeout) as sock:
        sock.settimeout(timeout)
        sock.sendall(packet)
        header = b""
        while len(header) < 7:
            chunk = sock.recv(7 - len(header))
            if not chunk:
                raise RuntimeError("Modbus connection closed")
            header += chunk
        tid, protocol, length, response_unit = struct.unpack(">HHHB", header)
        if tid != transaction or protocol != 0 or response_unit != unit:
            raise RuntimeError("Unexpected Modbus response header")
        body = b""
        expected = length - 1
        while len(body) < expected:
            chunk = sock.recv(expected - len(body))
            if not chunk:
                break
            body += chunk
    if not body:
        raise RuntimeError("Empty Modbus response")
    fn = body[0]
    if fn & 0x80:
        code = body[1] if len(body) > 1 else -1
        raise RuntimeError(f"Modbus exception {code}")
    if fn != function_code or len(body) < 2:
        raise RuntimeError("Invalid Modbus response")
    byte_count = body[1]
    data = body[2:2 + byte_count]
    if len(data) != byte_count:
        raise RuntimeError("Truncated Modbus response")
    return data


def _decode_probe(data: bytes, data_type: str) -> Any:
    if data_type == "string":
        text = data.replace(b"\xff\xff", b"").replace(b"\x00", b"").decode("ascii", "replace").strip()
        return text
    if len(data) < 2:
        raise RuntimeError("Probe returned too little data")
    if data_type == "int16":
        return struct.unpack(">h", data[:2])[0]
    if data_type == "uint32":
        if len(data) < 4:
            raise RuntimeError("Probe returned too little data")
        return struct.unpack(">I", data[:4])[0]
    return struct.unpack(">H", data[:2])[0]


def _verify_modbus(profile_id: str, host: str, port: int | None, unit: int | None, timeout: float = 3.0) -> dict[str, Any]:
    host = host.strip()
    if not host or len(host) > 253 or any(char in host for char in ("/", "\\", " ", "\t", "\r", "\n")):
        raise RuntimeError("Ungültiger Modbus-Host")
    profile = next((p for p in _profiles() if p.profile_id == profile_id), None)
    if profile is None:
        raise RuntimeError("Unknown profile")
    discovery = profile.discovery
    if discovery.get("method") != "modbus_tcp":
        raise RuntimeError("This profile has no Modbus verification metadata")
    actual_port = int(port or discovery.get("port") or 502)
    if actual_port < 1 or actual_port > 65535:
        raise RuntimeError("Modbus-Port muss zwischen 1 und 65535 liegen")
    units = [int(unit)] if unit is not None else [int(x) for x in _split(discovery.get("unitIds") or "1")]
    if any(actual_unit < 0 or actual_unit > 247 for actual_unit in units):
        raise RuntimeError("Modbus Unit-ID muss zwischen 0 und 247 liegen")
    attempts = []
    for actual_unit in units:
        probe_results = []
        all_ok = True
        for probe in discovery.get("probes", []):
            try:
                raw = _modbus_request(
                    host,
                    actual_port,
                    actual_unit,
                    probe.get("function", "input"),
                    int(probe["address"]),
                    int(probe.get("count", 1)),
                    timeout=timeout,
                )
                value = _decode_probe(raw, probe.get("dataType", "uint16"))
                expected = probe.get("expectedRegex")
                matched = True if not expected else re.fullmatch(expected, str(value)) is not None
                all_ok = all_ok and matched
                probe_results.append({"label": probe.get("label", "probe"), "value": value, "matched": matched})
            except Exception as exc:
                all_ok = False
                probe_results.append({"label": probe.get("label", "probe"), "error": str(exc), "matched": False})
        attempts.append({"unit": actual_unit, "verified": all_ok and bool(probe_results), "probes": probe_results})
        if attempts[-1]["verified"]:
            return {"profile_id": profile_id, "host": host, "port": actual_port, "verified": True, "attempts": attempts, "read_only": True}
    return {"profile_id": profile_id, "host": host, "port": actual_port, "verified": False, "attempts": attempts, "read_only": True}



def _shelly_host(value: Any) -> str:
    host = str(value or "").strip()
    if not host or len(host) > 255:
        raise RuntimeError("Shelly-IP/Hostname fehlt")
    if "://" in host or "/" in host or "\\" in host or any(ch.isspace() for ch in host):
        raise RuntimeError("Ungültiger Shelly-Hostname")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        # mDNS/DNS host names are allowed. The Setup Assistant itself runs only
        # on the trusted HA host network and this action is user initiated.
        if not re.fullmatch(r"[A-Za-z0-9_.:-]+", host):
            raise RuntimeError("Ungültiger Shelly-Hostname")
    else:
        if not (address.is_private or address.is_link_local or address.is_loopback):
            raise RuntimeError("Shelly muss im lokalen/private Netz liegen")
    return host


def _shelly_digest_authorization(
    challenge: str,
    *,
    username: str,
    password: str,
    method: str,
    uri: str,
) -> str:
    """Build RFC 7616 Digest auth, including Shelly Gen4 SHA-256."""

    if not str(challenge or "").lower().startswith("digest "):
        raise RuntimeError("Shelly lieferte keine unterstützte Digest-Authentifizierung")
    try:
        parts = urllib.request.parse_http_list(str(challenge)[7:])
        values = urllib.request.parse_keqv_list(parts)
    except Exception as exc:
        raise RuntimeError("Shelly Digest-Challenge konnte nicht gelesen werden") from exc
    realm = str(values.get("realm") or "")
    nonce = str(values.get("nonce") or "")
    opaque = str(values.get("opaque") or "")
    algorithm = str(values.get("algorithm") or "MD5").upper()
    qop_raw = str(values.get("qop") or "")
    qops = [item.strip().lower() for item in qop_raw.split(",") if item.strip()]
    qop = "auth" if "auth" in qops else (qops[0] if qops else "")
    if not realm or not nonce:
        raise RuntimeError("Shelly Digest-Challenge ist unvollständig")
    if qop and qop != "auth":
        raise RuntimeError(f"Shelly Digest qop '{qop}' wird nicht unterstützt")

    sess = algorithm.endswith("-SESS")
    base_algorithm = algorithm[:-5] if sess else algorithm
    if base_algorithm == "SHA-256":
        digest_fn = hashlib.sha256
    elif base_algorithm == "MD5":
        digest_fn = hashlib.md5
    else:
        raise RuntimeError(f"Shelly Digest-Algorithmus '{algorithm}' wird nicht unterstützt")

    def h(value: str) -> str:
        return digest_fn(value.encode("utf-8")).hexdigest()

    cnonce = secrets.token_hex(16)
    nc = "00000001"
    ha1 = h(f"{username}:{realm}:{password}")
    if sess:
        ha1 = h(f"{ha1}:{nonce}:{cnonce}")
    ha2 = h(f"{method}:{uri}")
    if qop:
        response = h(f"{ha1}:{nonce}:{nc}:{cnonce}:{qop}:{ha2}")
    else:
        response = h(f"{ha1}:{nonce}:{ha2}")

    fields = [
        f'username="{username}"',
        f'realm="{realm}"',
        f'nonce="{nonce}"',
        f'uri="{uri}"',
        f'algorithm={algorithm}',
        f'response="{response}"',
    ]
    if opaque:
        fields.append(f'opaque="{opaque}"')
    if qop:
        fields.extend([f"qop={qop}", f"nc={nc}", f'cnonce="{cnonce}"'])
    return "Digest " + ", ".join(fields)


def _shelly_open_json(
    request: urllib.request.Request,
    *,
    password: str,
    timeout: float,
) -> bytes:
    """Open one Shelly request and retry a 401 with RFC 7616 Digest auth."""

    opener = urllib.request.build_opener()
    try:
        with opener.open(request, timeout=max(0.5, float(timeout))) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        if exc.code != 401 or not password:
            raise
        challenge = str(exc.headers.get("WWW-Authenticate") or "")
        exc.close()
        split = urllib.parse.urlsplit(request.full_url)
        uri = split.path or "/"
        if split.query:
            uri += "?" + split.query
        authorization = _shelly_digest_authorization(
            challenge,
            username="admin",
            password=password,
            method=request.get_method(),
            uri=uri,
        )
        retry = urllib.request.Request(
            request.full_url,
            data=request.data,
            headers={**dict(request.header_items()), "Authorization": authorization},
            method=request.get_method(),
        )
        with opener.open(retry, timeout=max(0.5, float(timeout))) as response:
            return response.read()


def _shelly_rpc(
    host: str,
    method: str,
    params: dict[str, Any] | None = None,
    *,
    password: str = "",
    timeout: float = 5.0,
    method_endpoint: bool = False,
) -> dict[str, Any]:
    host = _shelly_host(host)
    base = f"http://{host}"
    script_custom_rpc = method in {
        "Script.PhaseStatus",
        "Script.SetPhaseMode",
        "Script.ResetPhaseFault",
    }
    if script_custom_rpc:
        # Shelly Script.addRpcHandler methods on EM Gen4 2.0.x are routed via
        # the method-specific GET endpoint. Generic POST /rpc returns HTTP 400.
        query = urllib.parse.urlencode(params or {})
        url = base + "/rpc/" + urllib.parse.quote(method, safe=".")
        if query:
            url += "?" + query
        body = None
        request_method = "GET"
        endpoint_response = True
    elif method_endpoint:
        # Shelly's own script uploader posts params directly to
        # /rpc/Script.PutCode. Use the same transport for source-code I/O.
        url = base + "/rpc/" + urllib.parse.quote(method, safe=".")
        body = params or {}
        request_method = "POST"
        endpoint_response = True
    else:
        url = base + "/rpc"
        body = {"id": 1, "method": method}
        if params is not None:
            body["params"] = params
        request_method = "POST"
        endpoint_response = False
    request = urllib.request.Request(
        url,
        data=None if body is None else json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method=request_method,
    )
    try:
        raw = _shelly_open_json(request, password=password, timeout=timeout)
    except urllib.error.HTTPError as exc:
        if exc.code == 401:
            raise RuntimeError("Shelly verlangt ein Gerätepasswort oder das Passwort ist falsch") from exc
        raise RuntimeError(f"Shelly HTTP {exc.code} bei {method}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"Shelly RPC {method} zu {host} fehlgeschlagen: {exc}") from exc
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Ungültige Shelly-Antwort bei {method}") from exc
    if not isinstance(payload, dict):
        raise RuntimeError(f"Ungültige Shelly-Antwort bei {method}")
    error = payload.get("error")
    if isinstance(error, dict):
        raise RuntimeError(
            f"Shelly RPC {method}: {error.get('code')} {error.get('message')}"
        )
    # Method-specific endpoints return the result object directly, while the
    # generic /rpc endpoint wraps it in {result: ...}.  Accept both forms.
    result = payload.get("result")
    if isinstance(result, dict):
        return result
    if endpoint_response:
        if isinstance(payload.get("code"), int) and int(payload.get("code", 0)) < 0:
            raise RuntimeError(f"Shelly RPC {method}: {payload.get('code')} {payload.get('message')}")
        return payload
    return {}


def _load_shelly_credentials() -> dict[str, Any]:
    data = _json_load(SHELLY_CREDENTIALS_FILE, {})
    return data if isinstance(data, dict) else {}


def _remember_shelly_credential(host: str, device_id: str, password: str) -> None:
    """Persist the generated/confirmed device credential immediately.

    This avoids locking the user out if the browser is closed after Shelly.SetAuth
    but before the setup draft is saved. The file is local to HA config and mode
    0600 through _atomic_json_write.
    """

    if not password:
        return
    with _STATE_WRITE_LOCK:
        data = _load_shelly_credentials()
        key = str(device_id or host).strip() or host
        data[key] = {
            "host": host,
            "device_id": device_id or None,
            "password": password,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        _atomic_json_write(SHELLY_CREDENTIALS_FILE, data)


def _known_shelly_password(host: str, device_id: str = "") -> str:
    data = _load_shelly_credentials()
    for key in (str(device_id or ""), str(host or "")):
        item = data.get(key)
        if isinstance(item, dict) and str(item.get("password") or ""):
            return str(item["password"])
    for item in data.values():
        if not isinstance(item, dict):
            continue
        if str(item.get("host") or "") == host or (device_id and str(item.get("device_id") or "") == device_id):
            return str(item.get("password") or "")
    return ""


def _shelly_credential_for_ui(host_value: Any, device_id_value: Any = "") -> dict[str, Any]:
    """Return one stored credential only after an explicit UI request."""

    host = _shelly_host(host_value)
    device_id = str(device_id_value or "").strip()
    password = _known_shelly_password(host, device_id)
    if not password:
        raise RuntimeError("Für diesen Shelly ist kein gespeichertes Gerätepasswort vorhanden")
    return {"host": host, "device_id": device_id or None, "password": password}


def _generate_shelly_password(length: int = SHELLY_PASSWORD_LENGTH) -> str:
    """Generate an RPC password that is strong and easy to copy/paste."""

    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789-_"
    actual = max(16, min(64, int(length)))
    return "".join(secrets.choice(alphabet) for _ in range(actual))


def _set_shelly_auth(
    host: str,
    *,
    current_password: str = "",
    new_password: str,
) -> dict[str, Any]:
    """Enable or rotate Shelly digest authentication and verify it immediately."""

    info = _shelly_rpc(host, "Shelly.GetDeviceInfo", {}, password="")
    realm = str(info.get("id") or info.get("auth_domain") or "").strip()
    if not realm:
        raise RuntimeError("Shelly-Geräte-ID für Authentifizierung fehlt")
    digest = hashlib.sha256(f"admin:{realm}:{new_password}".encode("utf-8")).hexdigest()
    _shelly_rpc(
        host,
        "Shelly.SetAuth",
        {"user": "admin", "realm": realm, "ha1": digest},
        password=current_password,
    )
    # DeviceInfo remains deliberately unauthenticated. Verify a protected RPC
    # endpoint with the newly generated password instead.
    _shelly_rpc(host, "Shelly.GetStatus", {}, password=new_password)
    secured = _shelly_rpc(host, "Shelly.GetDeviceInfo", {}, password="")
    if not bool(secured.get("auth_en", False)):
        raise RuntimeError("Shelly hat Geräteauthentifizierung nach SetAuth nicht bestätigt")
    return {
        "auth_enabled": True,
        "realm": realm,
        "device_id": secured.get("id"),
    }


def _discover_shelly_phase_switches(network_value: str | None = None) -> dict[str, Any]:
    """Find Shelly EM Gen4 devices without requiring Shelly/HA integration.

    Shelly.GetDeviceInfo is intentionally available even when device
    authentication is enabled, so protected devices can still be discovered.
    Only the bounded RFC1918 network selected by _validate_scan_network is
    scanned.
    """

    network = _validate_scan_network(network_value)
    hosts = [str(ip) for ip in network.hosts()]

    def probe(host: str) -> dict[str, Any] | None:
        if not _tcp_open(host, 80, timeout=0.12):
            return None
        try:
            info = _shelly_rpc(host, "Shelly.GetDeviceInfo", {}, password="", timeout=0.6)
        except Exception:
            return None
        if str(info.get("model") or "").upper() != SHELLY_EM_GEN4_MODEL:
            return None
        auth_enabled = bool(info.get("auth_en", False))
        verified_components: bool | None = None
        component_error = ""
        if not auth_enabled:
            try:
                status = _shelly_rpc(host, "Shelly.GetStatus", {}, password="", timeout=0.8)
                verified_components = "em1:0" in status and "switch:0" in status
                if not verified_components:
                    component_error = "em1:0 oder switch:0 fehlt"
            except Exception as exc:
                verified_components = False
                component_error = str(exc)
        return {
            "host": host,
            "id": info.get("id"),
            "mac": info.get("mac"),
            "model": info.get("model"),
            "gen": info.get("gen"),
            "app": info.get("app"),
            "fw_id": info.get("fw_id"),
            "auth_enabled": auth_enabled,
            "components_verified": verified_components,
            "component_error": component_error,
        }

    found: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(MAX_NETWORK_SCAN_WORKERS, 48)) as pool:
        futures = [pool.submit(probe, host) for host in hosts]
        for future in concurrent.futures.as_completed(futures):
            try:
                item = future.result()
            except Exception:
                item = None
            if item is not None:
                found.append(item)
    found.sort(key=lambda item: tuple(int(x) if x.isdigit() else 999 for x in str(item.get("host", "")).split(".")))
    return {
        "network": str(network),
        "results": found,
        "model": SHELLY_EM_GEN4_MODEL,
        "read_only": True,
    }


def _replace_script_cfg(code: str, key: str, value: Any) -> str:
    encoded = json.dumps(value, ensure_ascii=False)
    pattern = re.compile(rf"(^\s*{re.escape(key)}\s*:\s*)([^,\n]+)(,?)", re.MULTILINE)
    replaced, count = pattern.subn(lambda match: match.group(1) + encoded + match.group(3), code, count=1)
    if count != 1:
        raise RuntimeError(f"Shelly-Script-Konfiguration {key} nicht gefunden")
    return replaced


def _render_shelly_phase_script(data: dict[str, Any]) -> str:
    try:
        code = SHELLY_PHASE_SCRIPT_TEMPLATE.read_text(encoding="utf-8")
    except OSError as exc:
        raise RuntimeError("Gebündeltes Shelly-Phasenscript fehlt") from exc
    values = {
        "MAX_SWITCH_CURRENT_A": max(0.0, min(10.0, float(data.get("max_switch_current_a", 0.5) or 0.5))),
        "MAX_SWITCH_POWER_W": max(0.0, min(3000.0, float(data.get("max_switch_power_w", 100.0) or 100.0))),
        "ZERO_LOAD_HOLD_MS": int(max(0.0, min(120.0, float(data.get("zero_hold_seconds", 5.0) or 5.0))) * 1000),
        "MIN_SWITCH_INTERVAL_MS": int(max(0.0, min(7200.0, float(data.get("minimum_hold_seconds", 180.0) or 180.0))) * 1000),
        "COMMS_FAILSAFE_DELAY_MS": int(max(15.0, min(3600.0, float(data.get("failsafe_seconds", 60.0) or 60.0))) * 1000),
        "MQTT_ENABLED": False,
    }
    for key_name, value in values.items():
        code = _replace_script_cfg(code, key_name, value)
    return code


def _shelly_install_trace(host: str, step: str, detail: str = "") -> None:
    suffix = f" · {detail}" if detail else ""
    print(f"[Shelly phase install {host}] {step}{suffix}", flush=True)


def _utf8_chunks(text: str, max_bytes: int) -> list[str]:
    """Split text without ever breaking an UTF-8 codepoint or byte budget."""
    if max_bytes < 1:
        raise ValueError("max_bytes must be positive")
    chunks: list[str] = []
    current: list[str] = []
    current_bytes = 0
    for char in text:
        size = len(char.encode("utf-8"))
        if current and current_bytes + size > max_bytes:
            chunks.append("".join(current))
            current = []
            current_bytes = 0
        if size > max_bytes:
            raise RuntimeError("Ein einzelnes UTF-8-Zeichen überschreitet die Shelly-Uploadgröße")
        current.append(char)
        current_bytes += size
    if current:
        chunks.append("".join(current))
    return chunks


def _install_shelly_phase_script(data: dict[str, Any]) -> dict[str, Any]:
    """Install/update and optionally secure the phase-switch Shelly EM Gen4."""

    host = _shelly_host(data.get("host"))
    password = str(data.get("password") or "")
    secure_device = bool(data.get("secure_device", True))
    rotate_password = bool(data.get("rotate_password", False))

    _shelly_install_trace(host, "01 device_info")
    info = _shelly_rpc(host, "Shelly.GetDeviceInfo", {}, password="", timeout=5.0)
    model = str(info.get("model") or "").upper()
    if model != SHELLY_EM_GEN4_MODEL:
        raise RuntimeError(
            f"Gefunden wurde Modell {info.get('model') or 'unbekannt'}, erwartet wird Shelly EM Gen4 ({SHELLY_EM_GEN4_MODEL})"
        )
    auth_was_enabled = bool(info.get("auth_en", False))
    if auth_was_enabled and not password:
        password = _known_shelly_password(host, str(info.get("id") or ""))
    if auth_was_enabled and not password:
        raise RuntimeError(
            "Der Shelly ist bereits passwortgeschützt. Bitte vorhandenes Gerätepasswort einmal eingeben."
        )

    _shelly_install_trace(host, "02 status")
    status = _shelly_rpc(host, "Shelly.GetStatus", {}, password=password, timeout=5.0)
    if "em1:0" not in status:
        raise RuntimeError("Das Gerät liefert keinen em1:0-Messkanal; Shelly EM Gen4 erwartet")
    if "switch:0" not in status:
        raise RuntimeError("Das Gerät liefert keinen switch:0-Ausgang für den L2/L3-Schütz")

    _shelly_install_trace(host, "03 script_list")
    listing = _shelly_rpc(host, "Script.List", {}, password=password, timeout=5.0)
    scripts = listing.get("scripts") if isinstance(listing.get("scripts"), list) else []
    existing = next(
        (item for item in scripts if isinstance(item, dict) and str(item.get("name") or "") == SHELLY_PHASE_SCRIPT_NAME),
        None,
    )
    if existing is None:
        _shelly_install_trace(host, "04 script_create")
        created = _shelly_rpc(
            host, "Script.Create", {"name": SHELLY_PHASE_SCRIPT_NAME}, password=password, timeout=5.0
        )
        script_id = int(created.get("id"))
        was_running = False
    else:
        script_id = int(existing.get("id"))
        was_running = bool(existing.get("running"))
        _shelly_install_trace(host, "04 script_existing", f"id={script_id} running={was_running}")
        if was_running:
            raise RuntimeError(
                "Shelly-Phasenskript ist bereits aktiv. Bestehende Skripte aus Sicherheitsgründen "
                "nur im PV-Manager-Dashboard unter Konfiguration → Shelly-Skript aktualisieren: "
                "Dort werden vor dem Stop Backup, Lastfreiheit und Rollback geprüft."
            )

    code = _render_shelly_phase_script(data)
    code_size = len(code.encode("utf-8"))
    if code_size > SHELLY_PHASE_SCRIPT_MAX_BYTES:
        raise RuntimeError(
            f"Shelly-Phasenscript ist mit {code_size} Byte zu groß; "
            f"maximal {SHELLY_PHASE_SCRIPT_MAX_BYTES} Byte werden vom Installer zugelassen"
        )
    chunks = _utf8_chunks(code, SHELLY_PHASE_UPLOAD_CHUNK_BYTES)
    if not chunks:
        raise RuntimeError("Shelly-Script ist leer")
    _shelly_install_trace(host, "05 upload_begin", f"script={script_id} bytes={code_size} chunks={len(chunks)}")
    expected_len = 0
    for index, chunk in enumerate(chunks):
        chunk_bytes = len(chunk.encode("utf-8"))
        step = f"05 putcode {index + 1}/{len(chunks)}"
        _shelly_install_trace(host, step, f"bytes={chunk_bytes}")
        result = _shelly_rpc(
            host,
            "Script.PutCode",
            {"id": script_id, "code": chunk, "append": index > 0},
            password=password,
            timeout=15.0,
            method_endpoint=True,
        )
        expected_len += chunk_bytes
        try:
            remote_len = int(result.get("len"))
        except (TypeError, ValueError):
            remote_len = -1
        _shelly_install_trace(
            host,
            step + " ack",
            f"remote_len={remote_len} expected_total={expected_len}",
        )
        time.sleep(SHELLY_PHASE_UPLOAD_PAUSE_SECONDS)
    _shelly_install_trace(host, "05 upload_complete", f"bytes={expected_len}")

    # Do not trust Script.PutCode.len as the sole integrity signal. Some Gen4
    # firmware builds report a slightly different intermediate length around
    # the RPC chunk boundary. Read the stored script back and compare the
    # actual source byte-for-byte before enabling/running it.
    _shelly_install_trace(host, "05b verify_readback")
    readback_parts: list[str] = []
    read_offset = 0
    while True:
        part = _shelly_rpc(
            host,
            "Script.GetCode",
            {"id": script_id, "offset": read_offset, "len": 960},
            password=password,
            timeout=10.0,
            method_endpoint=True,
        )
        data_part = part.get("data")
        if not isinstance(data_part, str):
            raise RuntimeError("Shelly Script.GetCode lieferte beim Upload-Check keine Daten")
        readback_parts.append(data_part)
        received = len(data_part.encode("utf-8"))
        try:
            left = int(part.get("left", 0) or 0)
        except (TypeError, ValueError):
            left = 0
        if left <= 0:
            break
        if received <= 0:
            raise RuntimeError("Shelly Script.GetCode blieb beim Upload-Check ohne Fortschritt")
        read_offset += received
        if read_offset > SHELLY_PHASE_SCRIPT_MAX_BYTES + 4096:
            raise RuntimeError("Shelly Script.GetCode überschritt beim Upload-Check die erwartete Größe")
    readback = "".join(readback_parts)
    if readback != code:
        expected_bytes = code.encode("utf-8")
        actual_bytes = readback.encode("utf-8")
        first_diff = next(
            (i for i, (a, b) in enumerate(zip(expected_bytes, actual_bytes)) if a != b),
            min(len(expected_bytes), len(actual_bytes)),
        )
        start = max(0, first_diff - 16)
        end = min(max(len(expected_bytes), len(actual_bytes)), first_diff + 32)
        expected_ctx = expected_bytes[start:end].decode("utf-8", errors="backslashreplace")
        actual_ctx = actual_bytes[start:end].decode("utf-8", errors="backslashreplace")
        raise RuntimeError(
            "Shelly-Script nach Upload nicht identisch: "
            f"remote={len(actual_bytes)} B erwartet={len(expected_bytes)} B, "
            f"erste Abweichung bei Byte {first_diff}; "
            f"erwartet={expected_ctx!r}; remote={actual_ctx!r}"
        )
    _shelly_install_trace(host, "05b verify_ok", f"bytes={len(readback.encode('utf-8'))}")

    _shelly_install_trace(host, "06 enable_autostart")
    _shelly_rpc(
        host,
        "Script.SetConfig",
        {"id": script_id, "config": {"enable": True}},
        password=password,
        timeout=8.0,
    )
    _shelly_install_trace(host, "07 script_start")
    _shelly_rpc(host, "Script.Start", {"id": script_id}, password=password, timeout=10.0)
    time.sleep(0.8)

    _shelly_install_trace(host, "08 script_status")
    script_status = _shelly_rpc(
        host, "Script.GetStatus", {"id": script_id}, password=password, timeout=8.0
    )
    if not bool(script_status.get("running", False)):
        raise RuntimeError(
            f"Shelly-Script läuft nach Upload nicht: {script_status.get('errors') or 'unbekannter Fehler'}"
        )

    _shelly_install_trace(host, "09 phase_status")
    phase = None
    last_phase_error = None
    for attempt in range(1, 6):
        try:
            phase = _shelly_rpc(
                host,
                "Script.PhaseStatus",
                {"id": script_id},
                password=password,
                timeout=7.0,
            )
            break
        except RuntimeError as exc:
            last_phase_error = exc
            _shelly_install_trace(host, "09 phase_status_retry", f"attempt={attempt} error={exc}")
            time.sleep(0.5)
    if phase is None:
        raise RuntimeError(f"Shelly Script.PhaseStatus nach Start nicht erreichbar: {last_phase_error}")
    if int(phase.get("api_version") or 0) < 3:
        raise RuntimeError("Shelly-Phasenscript antwortet, aber nicht mit der erwarteten API-Version")

    generated_password = False
    rotated_password = False
    if secure_device and (not auth_was_enabled or rotate_password):
        _shelly_install_trace(host, "10 auth_begin")
        new_password = str(data.get("new_password") or "").strip() or _generate_shelly_password()
        # Persist before enabling auth so a post-write timeout cannot lose the credential.
        _remember_shelly_credential(host, str(info.get("id") or ""), new_password)
        _set_shelly_auth(
            host,
            current_password=password,
            new_password=new_password,
        )
        password = new_password
        generated_password = not bool(data.get("new_password"))
        rotated_password = auth_was_enabled
        info = _shelly_rpc(host, "Shelly.GetDeviceInfo", {}, password="", timeout=5.0)
        phase = _shelly_rpc(
            host,
            "Script.PhaseStatus",
            {"id": script_id},
            password=password,
            timeout=7.0,
        )
        _shelly_install_trace(host, "10 auth_complete")

    if password:
        _remember_shelly_credential(host, str(info.get("id") or ""), password)

    wallbox_settings = {
        "phase_switch_enabled": True,
        "phase_switch_transport": "shelly_rpc",
        "phase_switch_shelly_host": host,
        "phase_switch_shelly_script_id": script_id,
        "phase_switch_shelly_password": password,
        "phase_switch_shelly_auto_secure": secure_device,
        "phase_switch_shelly_timeout_seconds": 3.0,
        "phase_switch_zero_a": max(0.0, min(10.0, float(data.get("max_switch_current_a", 0.5) or 0.5))),
        "phase_switch_zero_w": max(0.0, min(3000.0, float(data.get("max_switch_power_w", 100.0) or 100.0))),
        "phase_switch_zero_hold_seconds": max(0.0, min(120.0, float(data.get("zero_hold_seconds", 5.0) or 5.0))),
        "phase_switch_min_hold_seconds": max(0.0, min(7200.0, float(data.get("minimum_hold_seconds", 180.0) or 180.0))),
        "phase_switch_idle_1p_enabled": True,
    }
    _shelly_install_trace(host, "11 complete", f"script={script_id}")
    return {
        "host": host,
        "device": {
            "id": info.get("id"),
            "model": info.get("model"),
            "mac": info.get("mac"),
            "fw_id": info.get("fw_id"),
        },
        "script_id": script_id,
        "updated_existing": existing is not None,
        "was_running": was_running,
        "phase_status": phase,
        "security": {
            "auth_enabled": bool(info.get("auth_en", False)),
            "auth_was_enabled": auth_was_enabled,
            "generated_password": generated_password,
            "rotated_password": rotated_password,
        },
        "wallbox_settings": wallbox_settings,
    }


def _check_shelly_phase_script(data: dict[str, Any]) -> dict[str, Any]:
    host = _shelly_host(data.get("host"))
    password = str(data.get("password") or "")
    script_id = int(data.get("script_id") or 0)
    info = _shelly_rpc(host, "Shelly.GetDeviceInfo", {}, password=password)
    phase = _shelly_rpc(host, "Script.PhaseStatus", {"id": script_id}, password=password)
    return {"host": host, "device": info, "phase_status": phase, "script_id": script_id}


def _status() -> dict[str, Any]:
    errors = []
    supervisor = core = store = {}
    try:
        supervisor = _api("/supervisor/info")
    except Exception as exc:
        errors.append(str(exc))
    try:
        core = _api("/core/info")
    except Exception as exc:
        errors.append(str(exc))
    try:
        store = _api("/store")
    except Exception as exc:
        errors.append(str(exc))
    all_entries = _config_entries()
    domains = sorted({entry["domain"] for entry in all_entries if entry.get("domain")})
    custom = CONFIG_DIR / "custom_components"
    pv_manifest = _json_load(custom / "pv_manager" / "manifest.json", {})
    flow_ready = None
    if pv_manifest and "pv_manager" not in domains:
        try:
            flow_ready = "pv_manager" in _flow_handlers()
        except Exception:
            pass  # A temporary Core outage is distinct from a missing handler.
    dashboard_url = None
    dashboards = _json_load(CONFIG_DIR / ".storage" / "lovelace_dashboards", {}).get("data", {}).get("items", [])
    entries = [e for e in all_entries if e.get("domain") == "pv_manager"]
    for entry in entries:
        if entry.get("state") != "loaded":
            continue
        wanted = (entry.get("options") or {}).get("dashboard_url_path") or (entry.get("data") or {}).get("dashboard_url_path") or "pv-manager"
        if re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)+", wanted) and any(d.get("url_path") == wanted for d in dashboards):
            dashboard_url = "/" + wanted
            break
    return {
        "assistant_version": ASSISTANT_VERSION,
        "payload_version": PAYLOAD_VERSION,
        "dashboard_url": dashboard_url,
        "config_dir": str(CONFIG_DIR),
        "network_subnets": _primary_subnets(),
        "modbus_manager_hubs": _modbus_manager_inventory(),
        "supervisor": supervisor,
        "core": core,
        "installed_domains": domains,
        "hacs_files": (custom / "hacs" / "manifest.json").exists(),
        "hacs_configured": "hacs" in domains,
        "marketplace_configured": "marketplace" in domains,
        "pv_manager_files": (custom / "pv_manager" / "manifest.json").exists(),
        "pv_manager_version": str(pv_manifest.get("version") or "") if isinstance(pv_manifest, dict) else "",
        "pv_manager_configured": "pv_manager" in domains,
        "pv_manager_flow_ready": flow_ready,
        "eos_installed": any(str(a.get("slug", "")).endswith("eos") and a.get("installed") for a in (store.get("addons", []) if isinstance(store, dict) else [])),
        "state": _json_load(STATE_FILE, {}),
        "errors": errors,
    }


def _validate_selection_meta(data: dict[str, Any]) -> None:
    meta = data.get("_selection_meta") if isinstance(data.get("_selection_meta"), dict) else {}
    if not meta:
        return
    row_count = int(meta.get("row_count") or 0)
    selected_count = int(meta.get("selected_count") or 0)
    actual = sum(len(data.get(key, [])) if isinstance(data.get(key), list) else 0 for key in DEVICE_MODEL_KEYS)
    if selected_count != actual:
        raise RuntimeError(f"Setup-Auswahl unvollständig übertragen ({actual}/{selected_count}); bestehender Plan bleibt unverändert")
    if row_count > 0 and selected_count == 0:
        raise RuntimeError("Gerätezeilen vorhanden, aber kein Geräteprofil übertragen; bestehender Plan bleibt unverändert")


def _setup_payload_base(payload: dict[str, Any]) -> dict[str, Any]:
    base = payload.get("base") if isinstance(payload.get("base"), dict) else {}
    if base:
        return {
            "entry_id": str(base.get("entry_id") or ""),
            "entry_version": int(base.get("entry_version") or 0),
            "fingerprint": str(base.get("fingerprint") or ""),
        }
    configured = _configured_pv_manager_model()
    return dict(configured.get("base") or {}) if isinstance(configured, dict) else {}


def _assert_setup_base_unchanged(payload: dict[str, Any]) -> None:
    supplied = payload.get("base") if isinstance(payload.get("base"), dict) else {}
    supplied_fingerprint = str(supplied.get("fingerprint") or "")
    if not supplied_fingerprint:
        return
    configured = _configured_pv_manager_model()
    current = configured.get("base") if isinstance(configured.get("base"), dict) else {}
    current_fingerprint = str(current.get("fingerprint") or "")
    if current_fingerprint and current_fingerprint != supplied_fingerprint:
        raise RuntimeError(
            "PV-Manager-Konfiguration wurde während der Bearbeitung geändert. "
            "Bitte Setup neu laden und die Änderungen erneut prüfen."
        )


def _clean_setup_payload(payload: dict[str, Any], *, for_plan: bool) -> dict[str, Any]:
    _validate_selection_meta(payload)
    _assert_setup_base_unchanged(payload)
    known = {p.profile_id: p for p in _profiles()}
    configured = _configured_pv_manager_model()
    existing_by_id: dict[str, dict[str, Any]] = {}
    for key in DEVICE_MODEL_KEYS:
        for item in configured.get(key, []) if isinstance(configured.get(key), list) else []:
            if isinstance(item, dict) and item.get("id"):
                existing_by_id[str(item["id"])] = item

    cleaned: dict[str, Any] = {
        "version": SETUP_PLAN_VERSION,
        "skip_inverters": payload.get("skip_inverters") is True,
        "skip_batteries": payload.get("skip_batteries") is True,
        "base": _setup_payload_base(payload),
        "created_at" if for_plan else "updated_at": datetime.now(timezone.utc).isoformat(),
        "installation_name": str(payload.get("installation_name") or "PV Manager")[:120],
        "forecast_profile": str(payload.get("forecast_profile") or "none"),
        "removed_device_ids": [
            str(value)[:160] for value in payload.get("removed_device_ids", [])
            if isinstance(value, str) and value
        ],
    }
    for key in DEVICE_MODEL_KEYS:
        raw = payload.get(key, [])
        values = raw if isinstance(raw, list) else []
        cleaned[key] = []
        for item in values[:32]:
            if isinstance(item, str):
                item = {"profile": item}
            if not isinstance(item, dict):
                continue
            profile_id = str(item.get("profile") or "")
            if profile_id not in known:
                continue
            if for_plan and known[profile_id].kind != DEVICE_KINDS[key]:
                raise RuntimeError(f"Geräteauswahl prüfen: {known[profile_id].display_name}")
            stable_id = str(item.get("id") or "")
            base_item = existing_by_id.get(stable_id, {}) if stable_id else {}
            merged_item = {**base_item, **item}
            device = _copy_model_device(merged_item, key, known)
            if device is None:
                continue
            cleaned[key].append(device)

    forecast = cleaned["forecast_profile"]
    if forecast != "none" and forecast not in known:
        cleaned["forecast_profile"] = "none"

    # A one-for-one replacement of the same profile retains the logical slot.
    # Never infer a replacement when multiple old/new wallboxes are involved.
    removed = set(cleaned["removed_device_ids"])
    old_wallboxes = [w for w in configured.get("wallboxes", []) if str(w.get("id")) in removed]
    new_wallboxes = [w for w in cleaned["wallboxes"] if w["id"] not in existing_by_id]
    if len(old_wallboxes) == len(new_wallboxes) == 1:
        old, new = old_wallboxes[0], new_wallboxes[0]
        if old.get("profile") == new.get("profile") and new.get("ha", {}).get("device_id"):
            old_id, new_id = str(old["id"]), new["id"]
            # Keep logical settings, but never copy stale transport or entity anchors.
            retained = {k: v for k, v in old.items() if k not in {
                "id", "name", "profile", "ha", "connection", "mappings", "_origin"
            }}
            new.update(retained)
            new.setdefault("mappings", {})
            new["id"] = old_id
            cleaned["removed_device_ids"] = [v for v in cleaned["removed_device_ids"] if v != old_id]
            for vehicle in cleaned["vehicles"]:
                if vehicle.get("wallbox_id") == new_id:
                    vehicle["wallbox_id"] = old_id

    # A new vehicle may be linked automatically only when exactly one wallbox
    # exists. Multiple wallboxes always require an explicit stable wallbox_id.
    wallbox_ids = [str(item.get("id")) for item in cleaned["wallboxes"] if item.get("id")]
    if len(wallbox_ids) == 1:
        for vehicle in cleaned["vehicles"]:
            if not vehicle.get("wallbox_id"):
                vehicle["wallbox_id"] = wallbox_ids[0]

    requested_count = sum(
        len(payload.get(key, [])) if isinstance(payload.get(key), list) else 0
        for key in DEVICE_MODEL_KEYS
    )
    stored_count = sum(len(cleaned.get(key, [])) for key in DEVICE_MODEL_KEYS)
    if stored_count != requested_count:
        raise RuntimeError(
            f"Setup-Daten nicht gespeichert: {requested_count} Geräte übertragen, "
            f"aber nur {stored_count} gültige Geräteprofile erkannt. Bestehende Daten bleiben unverändert"
        )
    if for_plan:
        if not configured:
            problem = _new_plant_problem(cleaned)
            if problem:
                raise RuntimeError(problem)
        _repair_mm_rows(_legacy_mm_rows(cleaned))
        if _legacy_mm_rows(cleaned):
            raise RuntimeError("Entferne das nicht zugeordnete Modbus-Gerät und wähle es in der Geräteauswahl erneut.")
    return cleaned


def _write_draft(draft: dict[str, Any]) -> dict[str, Any]:
    with _PLAN_HANDOFF_LOCK:
        cleaned = _clean_setup_payload(draft, for_plan=False)
        _atomic_json_write(DRAFT_FILE, cleaned)
    return cleaned


def _write_plan(plan: dict[str, Any]) -> dict[str, Any]:
    cleaned = _clean_setup_payload(plan, for_plan=True)
    with _STATE_WRITE_LOCK:
        _atomic_json_write(PENDING_PLAN, cleaned)
    _save_state({"pending_plan": str(PENDING_PLAN), "pending_plan_version": SETUP_PLAN_VERSION})
    return cleaned


def _save_plan_and_draft(plan: dict[str, Any]) -> dict[str, Any]:
    with _PLAN_HANDOFF_LOCK:
        cleaned = _write_plan(plan)
        try:
            _write_draft(cleaned)  # Both files must contain the same new device IDs.
        except Exception as exc:
            raise RuntimeError(f"Setup-Plan gespeichert. Der Entwurf konnte nicht gespeichert werden. {exc}") from exc
        return cleaned


def _commit_pv_manager_plan(plan: dict[str, Any]) -> dict[str, Any]:
    """Persist a setup plan and apply it to an existing PV Manager entry.

    The PV Manager config flow already owns the merge/migration rules. The
    Setup Assistant therefore never edits Home Assistant .storage directly; it
    starts the integration's setup-assistant flow and confirms the prepared
    plan. Updating the entry triggers PV Manager's normal update-listener reload.
    """

    with _PLAN_HANDOFF_LOCK:
        cleaned = _save_plan_and_draft(plan)
        try:
            return _apply_saved_plan(cleaned)
        except Exception as exc:
            raise RuntimeError(f"Setup-Plan gespeichert. Home Assistant hat die Übernahme nicht bestätigt. {exc}") from exc


def _apply_saved_plan(cleaned: dict[str, Any], *, first_install: bool = False) -> dict[str, Any]:
    entries = [
        entry for entry in _config_entries()
        if str(entry.get("domain") or "") == "pv_manager"
    ]
    if entries and first_install:
        raise RuntimeError("Anlage bereits eingerichtet / Installation already configured")
    if not entries and not first_install:
        return {
            "plan": cleaned,
            "committed": False,
            "existing_entry": False,
            "action": "add_integration",
        }
    if len(entries) > 1:
        raise RuntimeError(
            f"PV Manager Setup-Plan nicht automatisch übernommen: {len(entries)} Config Entries gefunden"
        )
    entry_id = str(entries[0].get("entry_id") or "") if entries else ""
    if entries and not entry_id:
        raise RuntimeError("PV Manager Config Entry besitzt keine entry_id")
    if "pv_manager" not in _flow_handlers():
        raise RuntimeError(
            "PV Manager Config-Flow ist im laufenden Home Assistant nicht verfügbar; Core neu starten und erneut speichern"
        )

    flow = _core_request(
        "config/config_entries/flow",
        "POST",
        {"handler": "pv_manager"},
        timeout=90,
    )
    if not isinstance(flow, dict):
        raise RuntimeError("PV Manager Config-Flow lieferte keine gültige Antwort")
    flow_id = str(flow.get("flow_id") or "")
    step_id = str(flow.get("step_id") or "")
    if flow.get("type") != "form" or step_id != "setup_assistant" or not flow_id:
        raise RuntimeError(
            f"PV Manager Setup-Plan konnte nicht übernommen werden: unerwarteter Config-Flow {flow.get('type')}/{step_id}"
        )
    if entries:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        _atomic_json_write(STATE_DIR / "backups" / stamp / "entry.json", entries[0])
    result = _core_request(
        f"config/config_entries/flow/{flow_id}",
        "POST",
        {"confirm": True},
        timeout=90,
    )
    if not isinstance(result, dict):
        raise RuntimeError("PV Manager Config-Flow Abschluss lieferte keine gültige Antwort")
    completed = (result.get("type") == "create_entry" if first_install else
                 result.get("type") == "abort" and result.get("reason") == "reconfigure_successful")
    if not completed:
        placeholders = result.get("description_placeholders") or {}
        missing = placeholders.get("missing") if isinstance(placeholders, dict) else None
        if result.get("type") == "form" and missing and missing != "–":
            raise RuntimeError(f"Prüfe die Anbindung der Geräte. Fehlende Zuordnungen: {missing}")
        raise RuntimeError(
            "PV Manager Setup-Plan wurde nicht bestätigt: "
            f"{result.get('type')}/{result.get('reason') or result.get('step_id') or 'unbekannt'}"
        )

    # The config-flow consumes the plan. Seeing it still present means the
    # update path did not actually commit the prepared configuration.
    if PENDING_PLAN.exists():
        raise RuntimeError("PV Manager meldete Erfolg, hat den Setup-Plan aber nicht konsumiert")
    return {
        "plan": cleaned,
        "committed": True,
        "existing_entry": bool(entries),
        "entry_id": entry_id,
        "reload_requested": True,
        "flow_result": {"type": result.get("type"), "reason": result.get("reason")},
    }


def _decision_log_config() -> dict[str, Any]:
    cfg = dict(DECISION_LOG_DEFAULTS)
    raw = _json_load(DECISION_LOG_CONFIG, {})
    if isinstance(raw, dict):
        cfg.update(raw)
    cfg["enabled"] = bool(cfg.get("enabled", True))
    cfg["mode"] = "detail" if str(cfg.get("mode", "detail")) == "detail" else "normal"
    cfg["retention_days"] = max(1, min(30, int(cfg.get("retention_days", 14))))
    cfg["max_mb"] = max(10, min(100, int(cfg.get("max_mb", 100))))
    cfg["snapshot_minutes"] = max(1, min(60, int(cfg.get("snapshot_minutes", 5))))
    cfg.update(_thermal_log_options(cfg))
    return cfg

def _thermal_log_options(cfg):
    return {"thermal_enabled": cfg.get("thermal_enabled") is not False,
            "thermal_months": cfg.get("thermal_months") if cfg.get("thermal_months") in (6,12,24,48) else 24,
            "thermal_max_mb": cfg.get("thermal_max_mb") if cfg.get("thermal_max_mb") in (10,50,100,200) else 50}

def _thermal_files():
    return sorted(THERMAL_LOG_DIR.glob("*/thermal-*.jsonl.gz"))

def _thermal_rows():
    for path in _thermal_files():
        try:
            with gzip.open(path,"rt",encoding="utf-8") as f:
                for line in f:
                    try:
                        row = json.loads(line)
                        if isinstance(row,dict): yield row
                    except ValueError: continue
        except (OSError, EOFError): continue

def _thermal_stats():
    files = _thermal_files()
    total = 0
    for path in files:
        try: total += path.stat().st_size
        except OSError: continue
    count=0; oldest=None; newest=None
    for row in _thermal_rows():
        t=row.get("timestamp")
        if not isinstance(t,str): continue
        count+=1; oldest=min(oldest,t) if oldest else t; newest=max(newest,t) if newest else t
    return {"files":len(files),"bytes":total,"mb":round(total/1024/1024,3),"records":count,"oldest":oldest,"newest":newest}

def _write_thermal_archive(format, binary):
    if format == "csv":
        out=io.TextIOWrapper(binary,encoding="utf-8-sig",newline="")
        base=["schema","entry_id","run_id","vehicle_id","timestamp","received_at","recorded_at","timestamp_quality","climate_state","climate_quality","inside_c_effective","target_c_effective","target_c_quality","motion_state","motion_quality","distance_since_last_odometer_km","payload_repeat","energy_counter_reset","charging_status","home_session_confirmed","wallbox_id","last_observed_driving_at","standstill_minutes_since_last_observed_driving","wallbox_interpolated_kwh","wallbox_integrated_kwh","wallbox_counter_interpolated_raw","wallbox_counter_interpolated_kwh","wallbox_preferred_kwh","wallbox_preferred_source","wallbox_preferred_segment","wallbox_quality"]
        sensors=["energy_added_kwh","soc_pct","inside_c","outside_c","target_c","climate","cabin_active","preconditioning","charging","connected","driving","speed_kmh","gear","odometer_km","battery_heater"]
        fields=["value","at","received_at","time_quality","entity","unit","hvac_action","current_temperature","target_temperature","temperature_unit"]
        wallfields=["at","power_w","current_a","phases","power_source","integrated_kwh","segment","counter_raw","counter_attribute","counter_scale_kwh","counter_kwh","counter_quality","counter_segment","raw_metrics"]
        keys=base+[f"{name}.{field}" for name in sensors for field in fields]+[f"{name}.{field}" for name in ("wallbox_before","wallbox_after") for field in wallfields]
        writer=csv.DictWriter(out,fieldnames=keys);writer.writeheader()
        for row in _thermal_rows():
            flat={k:row.get(k) for k in base}
            for name in sensors:
                for field in fields: flat[f"{name}.{field}"]=(row.get("data",{}).get(name) or {}).get(field)
            for name in ("wallbox_before","wallbox_after"):
                for field in wallfields:
                    value=(row.get(name) or {}).get(field)
                    flat[f"{name}.{field}"]=json.dumps(value,ensure_ascii=False,separators=(",",":")) if isinstance(value,dict) else value
            writer.writerow(flat)
        out.flush();out.detach()
        return
    with zipfile.ZipFile(binary,"w",compression=zipfile.ZIP_STORED) as zf:
        for path in _thermal_files():
            try: zf.write(path,f"thermal_logs/{path.parent.name}/{path.name}")
            except OSError: continue

def _thermal_archive(format):
    out=io.BytesIO();_write_thermal_archive(format,out);return out.getvalue()

def _decision_log_stats() -> dict[str, Any]:
    files = sorted(DECISION_LOG_DIR.glob("decision-*.jsonl")) if DECISION_LOG_DIR.exists() else []
    files = [p for p in files if p.is_file()]
    total = sum(p.stat().st_size for p in files)
    newest = max((p.stat().st_mtime for p in files), default=None)
    oldest = min((p.stat().st_mtime for p in files), default=None)
    return {
        "files": len(files),
        "bytes": total,
        "mb": round(total / 1024 / 1024, 2),
        "oldest": datetime.fromtimestamp(oldest, timezone.utc).isoformat() if oldest else None,
        "newest": datetime.fromtimestamp(newest, timezone.utc).isoformat() if newest else None,
    }

def _save_decision_log_config(data: dict[str, Any]) -> dict[str, Any]:
    cfg = dict(_decision_log_config())
    for key in ("enabled", "mode", "retention_days", "max_mb", "snapshot_minutes", "thermal_enabled", "thermal_months", "thermal_max_mb"):
        if key in data:
            cfg[key] = data[key]
    cfg["enabled"] = bool(cfg.get("enabled", True))
    cfg["mode"] = "detail" if str(cfg.get("mode", "detail")) == "detail" else "normal"
    cfg["retention_days"] = max(1, min(30, int(cfg.get("retention_days", 14))))
    cfg["max_mb"] = max(10, min(100, int(cfg.get("max_mb", 100))))
    cfg["snapshot_minutes"] = max(1, min(60, int(cfg.get("snapshot_minutes", 5))))
    cfg.update(_thermal_log_options(cfg))
    DECISION_LOG_CONFIG.parent.mkdir(parents=True, exist_ok=True)
    tmp = DECISION_LOG_CONFIG.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(DECISION_LOG_CONFIG)
    return cfg

def _decision_log_archive(hours: int | None = None, diagnostic: bool = False) -> bytes:
    cutoff = time.time() - max(1, int(hours)) * 3600 if hours else None
    files = []
    if DECISION_LOG_DIR.exists():
        for path in sorted(DECISION_LOG_DIR.glob("decision-*.jsonl")):
            if path.is_file() and (cutoff is None or path.stat().st_mtime >= cutoff):
                files.append(path)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in files:
            if cutoff is None:
                zf.write(path, f"decision_logs/{path.name}")
                continue
            kept: list[str] = []
            try:
                for line in path.read_text(encoding="utf-8").splitlines():
                    try:
                        item = json.loads(line)
                        stamp = datetime.fromisoformat(str(item.get("timestamp") or "").replace("Z", "+00:00"))
                        if stamp.timestamp() >= cutoff:
                            kept.append(line)
                    except Exception:
                        continue
            except OSError:
                continue
            if kept:
                zf.writestr(f"decision_logs/{path.name}", "\n".join(kept) + "\n")
        # Keep the preceding hourly segment for the initial replay checkpoint.
        raw_dir = CONFIG_DIR / "pv_manager_raw_logs"
        for path in sorted(raw_dir.glob("*/raw-*.jsonl.gz")):
            try:
                if cutoff is None or path.stat().st_mtime >= cutoff - 3600:
                    zf.writestr(f"raw_logs/{path.parent.name}/{path.name}", path.read_bytes())
            except OSError:
                continue
        zf.writestr("pv_manager_logging.json", json.dumps(_decision_log_config(), ensure_ascii=False, indent=2))
        zf.writestr("log_stats.json", json.dumps(_decision_log_stats(), ensure_ascii=False, indent=2))
        if diagnostic:
            manifest = _json_load(CONFIG_DIR / "custom_components" / "pv_manager" / "manifest.json", {})
            zf.writestr("pv_manager_manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
            state = _json_load(STATE_FILE, {})
            # Setup state is intended for diagnostics and contains no HA auth token.
            zf.writestr("setup_assistant_state.json", json.dumps(state, ensure_ascii=False, indent=2, default=str))
    return out.getvalue()

class Handler(BaseHTTPRequestHandler):
    server_version = f"PVManagerSetup/{ASSISTANT_VERSION}"

    def _allow_ingress(self) -> bool:
        """Trust the peer address, never client-controlled proxy headers."""
        try:
            peer = ipaddress.ip_address(self.client_address[0])
            if isinstance(peer, ipaddress.IPv6Address) and peer.ipv4_mapped:
                peer = peer.ipv4_mapped
            if peer == ipaddress.ip_address("172.30.32.2"):
                return True
        except (ValueError, TypeError, IndexError):
            pass
        self._json({"ok": False, "error": "Zugriff ausschließlich über Home Assistant Ingress"}, 403)
        return False

    def log_message(self, fmt: str, *args: Any) -> None:
        print(f"{self.address_string()} - {fmt % args}")

    def _send(self, status: int, body: bytes, content_type: str = "application/json; charset=utf-8") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload: Any, status: int = 200) -> None:
        self._send(status, json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8"))

    def _body(self, maximum: int = 1024 * 1024) -> dict[str, Any]:
        """Read a JSON request body through Home Assistant Ingress.

        Ingress may forward fetch() requests without Content-Length and use
        Transfer-Encoding: chunked instead. Treating that case as an empty
        body silently discarded setup plans and drafts.
        """
        length_header = self.headers.get("Content-Length")
        if length_header:
            length = int(length_header)
            if length < 0 or length > maximum:
                raise RuntimeError("JSON-Anfrage ist zu groß")
            raw = self.rfile.read(length) if length else b""
            if len(raw) != length:
                raise RuntimeError("JSON-Anfrage wurde unvollständig übertragen")
        elif "chunked" in (self.headers.get("Transfer-Encoding") or "").lower():
            chunks: list[bytes] = []
            total = 0
            while True:
                raw_line = self.rfile.readline()
                if raw_line == b"":
                    raise RuntimeError("Chunked-JSON-Anfrage wurde vorzeitig beendet")
                line = raw_line.strip()
                if not line:
                    continue
                try:
                    size = int(line.split(b";", 1)[0], 16)
                except ValueError as exc:
                    raise RuntimeError("Ungültige Chunked-JSON-Übertragung") from exc
                if size == 0:
                    while self.rfile.readline().strip():
                        pass
                    break
                total += size
                if total > maximum:
                    raise RuntimeError("JSON-Anfrage ist zu groß")
                chunk = self.rfile.read(size)
                if len(chunk) != size:
                    raise RuntimeError("Chunked-JSON-Anfrage wurde unvollständig übertragen")
                chunks.append(chunk)
                crlf = self.rfile.read(2)
                if crlf != b"\r\n":
                    raise RuntimeError("Ungültige Chunked-JSON-Übertragung")
            raw = b"".join(chunks)
        else:
            raw = b""

        if not raw:
            return {}
        parsed = json.loads(raw.decode("utf-8"))
        if not isinstance(parsed, dict):
            raise RuntimeError("JSON-Anfrage muss ein Objekt enthalten")
        return parsed

    def _raw_body(self, maximum: int = MAX_UPLOAD) -> bytes:
        """Read a binary upload from HA Ingress (Content-Length or chunked)."""
        length_header = self.headers.get("Content-Length")
        if length_header:
            length = int(length_header)
            if length <= 0:
                raise RuntimeError("Upload enthält keine Daten")
            if length > maximum:
                raise RuntimeError("Upload überschreitet 50 MB")
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise RuntimeError("Upload wurde unvollständig übertragen")
            return raw

        if "chunked" in (self.headers.get("Transfer-Encoding") or "").lower():
            chunks: list[bytes] = []
            total = 0
            while True:
                raw_line = self.rfile.readline()
                if raw_line == b"":
                    raise RuntimeError("Chunked-Upload wurde vorzeitig beendet")
                line = raw_line.strip()
                if not line:
                    continue
                try:
                    size = int(line.split(b";", 1)[0], 16)
                except ValueError as exc:
                    raise RuntimeError("Ungültige Chunked-Upload-Übertragung") from exc
                if size == 0:
                    # Consume optional trailer headers.
                    while self.rfile.readline().strip():
                        pass
                    break
                total += size
                if total > maximum:
                    raise RuntimeError("Upload überschreitet 50 MB")
                chunk = self.rfile.read(size)
                if len(chunk) != size:
                    raise RuntimeError("Upload wurde unvollständig übertragen")
                chunks.append(chunk)
                # CRLF after each chunk.
                self.rfile.read(2)
            raw = b"".join(chunks)
            if not raw:
                raise RuntimeError("Upload enthält keine Daten")
            return raw

        raise RuntimeError("Upload enthält keine erkennbare Dateilänge")

    def do_GET(self) -> None:
        if not self._allow_ingress():
            return
        try:
            path = self.path.split("?", 1)[0]
            if path == "/i18n.js" or path.endswith("/i18n.js"):
                return self._send(200, Path("/app/i18n.js").read_bytes(), "text/javascript; charset=utf-8")
            if path == "/setup-guide.js" or path.endswith("/setup-guide.js"):
                return self._send(200, Path("/app/setup-guide.js").read_bytes(), "text/javascript; charset=utf-8")
            if path.endswith("/api/grid-meters"):
                states = _core_request("states", timeout=30)
                return self._json(sorted(
                    item["entity_id"] for item in states
                    if str(item.get("entity_id", "")).startswith("sensor.")
                    and (item.get("attributes") or {}).get("unit_of_measurement") in {"W", "kW"}
                ))
            if path.endswith("/api/status") or path == "/api/status":
                return self._json(_status())
            if path.endswith("/api/logging/config") or path == "/api/logging/config":
                return self._json({"ok": True, "config": _decision_log_config(), "stats": _decision_log_stats(), "thermal_stats": _thermal_stats()})
            if path.endswith("/api/logging/thermal/download"):
                query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
                fmt = (query.get("format") or ["zip"])[0]
                # Spool large exports to disk instead of building a multi-year
                # uncompressed CSV in Raspberry Pi memory.
                with tempfile.TemporaryFile() as body:
                    _write_thermal_archive(fmt,body)
                    size=body.tell();body.seek(0)
                    self.send_response(200)
                    self.send_header("Content-Type", "text/csv; charset=utf-8" if fmt=="csv" else "application/zip")
                    self.send_header("Content-Length",str(size))
                    self.send_header("Cache-Control","no-store")
                    self.end_headers();shutil.copyfileobj(body,self.wfile)
                return
            if path.endswith("/api/logging/download") or path == "/api/logging/download":
                query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
                hours = int((query.get("hours") or ["0"])[0] or 0)
                body = _decision_log_archive(hours=hours or None, diagnostic=False)
                return self._send(200, body, "application/zip")
            if path.endswith("/api/logging/diagnostic") or path == "/api/logging/diagnostic":
                body = _decision_log_archive(hours=None, diagnostic=True)
                return self._send(200, body, "application/zip")
            if path.endswith("/api/update/github") or path == "/api/update/github":
                return self._json({"ok": False, "error": "App Store verwenden / Use the app store"}, 409)
            if path.endswith("/api/catalog") or path == "/api/catalog":
                return self._json([asdict(p) for p in _profiles()])
            if path.endswith('/api/supply-groups') or path == '/api/supply-groups':
                return self._json(_supply_groups_workspace())
            if path.endswith("/api/installation") or path == "/api/installation":
                return self._json(_installation_model())
            if path.endswith("/api/eos/workspace") or path == "/api/eos/workspace":
                return self._json(_eos_workspace())
            if path.endswith("/api/eos/audit/latest"):
                return self._json({"ok": True, "result": _latest_eos_audit()})
            if path.endswith("/api/eos/audit/download"):
                params = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
                name = (params.get("archive") or [""])[0]
                if not re.fullmatch(r"eos-data-audit-\d{8}T\d{6}Z\.zip", name):
                    return self._json({"ok": False, "error": "Ungültiger Audit-Dateiname"}, 400)
                archive = EOS_AUDIT_DIR / name
                if not archive.is_file():
                    return self._json({"ok": False, "error": "Audit-Datei nicht gefunden"}, 404)
                body = archive.read_bytes()
                return self._send(200, body, "application/zip")
            if path.endswith("/api/scan") or path == "/api/scan":
                return self._json(_scan_profiles())
            if path.endswith("/api/network") or path == "/api/network":
                return self._json({"subnets": _primary_subnets()})
            if path.endswith("/api/plan") or path == "/api/plan":
                return self._json(_json_load(PENDING_PLAN, {}))
            if path.endswith("/api/draft") or path == "/api/draft":
                return self._json(_json_load(DRAFT_FILE, {}))
            if path.endswith("/api/service-info") or path == "/api/service-info":
                return self._json(_service_info(reveal=False))
            html = Path("/app/index.html").read_bytes().replace(b"__SETUP_VERSION__", ASSISTANT_VERSION.encode("ascii"))
            return self._send(200, html, "text/html; charset=utf-8")
        except Exception as exc:
            print(f"[Setup Assistant error] {path}: {exc}", flush=True)
            self._json({"ok": False, "error": str(exc)}, 500)

    def do_POST(self) -> None:
        if not self._allow_ingress():
            return
        try:
            path = self.path.split("?", 1)[0]
            if path.endswith(("/api/update/github/install", "/api/upload/pv-manager")):
                return self._json({"ok": False, "error": "App Store verwenden / Use the app store"}, 409)
            data = self._body(IMPORT_MAX_REQUEST) if path.endswith("/api/import/preview") else self._body()
            if path.endswith("/api/import/preview"):
                result = preview_import(data.get("source"), data.get("files"), {p.profile_id: p.kind for p in _profiles()})
                return self._json({"ok": True, "result": result})
            if path.endswith('/api/supply-groups'):
                result=_supply_groups_save(data)
                return self._json({'ok':True,'result':result})
            if path.endswith("/api/service-info/reveal"):
                if data.get("confirm") is not True:
                    return self._json({"ok": False, "error": "Explizite Bestätigung erforderlich"}, 400)
                return self._json(_service_info(reveal=True))
            if path.endswith("/api/logging/config"):
                cfg = _save_decision_log_config(data)
                return self._json({"ok": True, "config": cfg, "stats": _decision_log_stats(), "thermal_stats": _thermal_stats()})
            if path.endswith("/api/shelly-phase/discover"):
                result = _discover_shelly_phase_switches(str(data.get("network") or "") or None)
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/shelly-phase/install"):
                result = _install_shelly_phase_script(data)
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/shelly-phase/credential"):
                result = _shelly_credential_for_ui(data.get("host"), data.get("device_id"))
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/shelly-phase/check"):
                result = _check_shelly_phase_script(data)
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/discover/network"):
                result = _discover_network(
                    str(data.get("network") or "") or None,
                    [str(x) for x in data.get("profile_ids", []) if x] if isinstance(data.get("profile_ids"), list) else None,
                )
                _save_state({"last_network_discovery": {"network": result.get("network"), "found": len(result.get("results", []))}})
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/setup/prepare"):
                result = _prepare_profile(str(data.get("profile_id") or ""), str(data.get("repository_approval") or ""))
                _save_state({f"prepare_{data.get('profile_id')}": result})
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/config-flow/start"):
                facts = data.get("facts") if isinstance(data.get("facts"), dict) else {}
                result = _start_profile_flow(str(data.get("profile_id") or ""), facts)
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/config-flow/submit"):
                facts = data.get("facts") if isinstance(data.get("facts"), dict) else {}
                user_input = data.get("user_input") if isinstance(data.get("user_input"), dict) else {}
                result = _submit_profile_flow(
                    str(data.get("profile_id") or ""),
                    str(data.get("flow_id") or ""),
                    user_input,
                    facts,
                )
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/install/hacs"):
                result = _install_addon(HACS_REPO, "get_hacs", "Get HACS")
                _save_state({"hacs_bootstrap": result})
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/install/eos"):
                result = _install_addon(EOS_REPO, "eos", "Akkudoktor-EOS")
                _save_state({"eos": result})
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/eos/validate"):
                base_url, _health, current = _eos_connection()
                workspace = _eos_workspace()
                result = _validate_eos_configuration(
                    data.get("devices"),
                    current_config=current,
                    schema=_eos_schema_info(base_url),
                    pv_setup=workspace.get("pv_setup", {}) if isinstance(workspace, dict) else {},
                )
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/eos/template"):
                result = _save_eos_template(data)
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/eos/write"):
                result = _write_eos_configuration(data)
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/eos/forecast/sync"):
                result = _sync_eos_solcast_forecast()
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/eos/audit/run"):
                result = _run_eos_audit(int(data.get("days", 42)))
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/install/pv-manager"):
                result = _install_pv_manager_payload()
                _save_state({"pv_manager": result})
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/install/component"):
                profile_id = str(data.get("profile_id") or "")
                profile = next((p for p in _profiles() if p.profile_id == profile_id), None)
                if profile is None:
                    raise RuntimeError("Unknown profile")
                installation = profile.installation
                method = installation.get("method")
                if method == "core":
                    return self._json({"ok": True, "result": {"action": "configure_core", "domain": installation.get("domain")}})
                if method == "addon":
                    repository = str(installation.get("addonRepository") or "")
                    slug = str(installation.get("addonSlug") or "")
                    if not repository or not slug:
                        raise RuntimeError("App profile is missing repository/slug metadata")
                    result = _install_addon(repository, slug, profile.display_name)
                    _save_state({f"addon_{slug}": result})
                    return self._json({"ok": True, "result": result})
                if method != "hacs":
                    return self._json({"ok": False, "error": "This profile requires an already configured or manual integration"}, 409)
                domain = str(installation.get("domain") or "")
                if domain in _flow_handlers():
                    result = {"action": "already_available", "ready": True, "restart_required": False}
                else:
                    result = _prepare_custom_dependency(str(installation.get("repository") or ""), domain,
                                                        str(data.get("repository_approval") or ""))
                _save_state({f"component_{domain}": result})
                return self._json({"ok": True, "result": result, "restart_required": result["restart_required"]})
            if path.endswith("/api/verify/modbus"):
                result = _verify_modbus(str(data.get("profile_id") or ""), str(data.get("host") or ""), int(data["port"]) if data.get("port") else None, int(data["unit"]) if data.get("unit") is not None else None)
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/plan/activate"):
                with _PLAN_HANDOFF_LOCK:
                    plan = _json_load(PENDING_PLAN, {})
                    if not plan or plan.get("base", {}).get("entry_id"):
                        raise RuntimeError("Einrichtungsplan prüfen / Check setup plan")
                    result = _apply_saved_plan(plan, first_install=True)
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/plan/commit"):
                STATE_DIR.mkdir(parents=True, exist_ok=True)
                LAST_SELECTION_RAW.write_text(json.dumps({"endpoint": "plan_commit", "received_at": datetime.now(timezone.utc).isoformat(), "payload": _redact_setup_secrets(data)}, indent=2, ensure_ascii=False), encoding="utf-8")
                result = _commit_pv_manager_plan(data)
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/plan"):
                STATE_DIR.mkdir(parents=True, exist_ok=True)
                LAST_SELECTION_RAW.write_text(json.dumps({"endpoint": "plan", "received_at": datetime.now(timezone.utc).isoformat(), "payload": _redact_setup_secrets(data)}, indent=2, ensure_ascii=False), encoding="utf-8")
                result = _save_plan_and_draft(data)
                return self._json({"ok": True, "result": result})
            if path.endswith("/api/draft"):
                STATE_DIR.mkdir(parents=True, exist_ok=True)
                LAST_SELECTION_RAW.write_text(json.dumps({"endpoint": "draft", "received_at": datetime.now(timezone.utc).isoformat(), "payload": _redact_setup_secrets(data)}, indent=2, ensure_ascii=False), encoding="utf-8")
                return self._json({"ok": True, "result": _write_draft(data)})
            if path.endswith("/api/restore/component"):
                result = _restore_component(str(data.get("domain") or ""))
                _save_state({f"restore_{result['domain']}": result})
                return self._json({"ok": True, "result": result, "restart_required": True})
            if path.endswith("/api/restart-core"):
                _api("/core/check", "POST", {}, timeout=180)
                _api("/core/restart", "POST", {}, timeout=120)
                return self._json({"ok": True, "result": "Home Assistant restart requested"}, 202)
            return self._json({"ok": False, "error": "Unknown endpoint"}, 404)
        except Exception as exc:
            self._json({"ok": False, "error": str(exc)}, 500)


def main() -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    print(f"PV Manager Setup Assistant {ASSISTANT_VERSION} listening on {PORT} (HA config: {CONFIG_DIR})")

    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
