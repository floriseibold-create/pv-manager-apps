"""Read-only, bounded EOS history audit and downloadable evidence bundle.

All EOS requests must be GET. This module deliberately never sends changes to EOS.
"""
from __future__ import annotations

import csv
import io
import json
import math
import statistics
import urllib.parse
import urllib.request
import urllib.error
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

MAX_KEYS = 80
MAX_PREDICTION_KEYS = 24
MAX_RESPONSE_BYTES = 10 * 1024 * 1024
MAX_ARCHIVE_BYTES = 60 * 1024 * 1024
MAX_SAVED_ARCHIVES = 5


def eos_get_json(base_url: str, path: str, *, timeout: int = 12) -> Any:
    """Bound EOS responses, prohibit arbitrary URLs and read with GET only."""
    if not path.startswith('/v1/') or '://' in path or '\\' in path:
        raise ValueError('Unerlaubter EOS-API-Pfad')
    request = urllib.request.Request(base_url.rstrip('/') + path, method='GET', headers={'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f'EOS GET {path.split("?")[0]}: HTTP {exc.code}') from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f'EOS GET {path.split("?")[0]}: {exc.reason}') from exc
    if len(raw) > MAX_RESPONSE_BYTES:
        raise RuntimeError('EOS-Serie überschreitet die Sicherheitsgrenze von 10 MB; Export dieses Kanals ausgelassen')
    try:
        return json.loads(raw.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError('EOS lieferte keine gültige JSON-Serie') from exc


def key_list(payload: Any) -> list[str]:
    if isinstance(payload, dict):
        payload = payload.get('keys', payload.get('data', []))
    if not isinstance(payload, list):
        raise ValueError('EOS-Schlüsselliste besitzt ein unbekanntes Format')
    return list(dict.fromkeys(str(key) for key in payload if isinstance(key, str) and 0 < len(key) <= 180))


def parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        result = datetime.fromisoformat(value.strip().replace('Z', '+00:00'))
        return result.replace(tzinfo=timezone.utc) if result.tzinfo is None else result.astimezone(timezone.utc)
    except ValueError:
        return None


def extract_records(payload: Any) -> tuple[list[tuple[str, Any]], bool]:
    """Support EOS pandas Series orient=index and conventional time/value envelopes."""
    if isinstance(payload, dict):
        for wrapper in ('data', 'series', 'values', 'root'):
            nested = payload.get(wrapper)
            if isinstance(nested, (list, dict)):
                extracted, recognized = extract_records(nested)
                if recognized:
                    return extracted, True
        if not payload:
            return [], True
        records = [(timestamp, value) for timestamp, value in payload.items() if parse_time(timestamp)]
        if records:
            return records, True
        return [], False
    if isinstance(payload, list):
        if not payload:
            return [], True
        rows: list[tuple[str, Any]] = []
        for item in payload:
            if not isinstance(item, dict):
                return [], False
            date = item.get('datetime', item.get('timestamp', item.get('time')))
            if not parse_time(date):
                return [], False
            rows.append((str(date), item.get('value', item.get('data'))))
        return rows, True
    return [], False


def _number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def summarize_series(key: str, payload: Any, days: int, now: datetime) -> tuple[dict[str, Any], list[tuple[str, Any]]]:
    rows, recognized = extract_records(payload)
    cutoff = now - timedelta(days=days)
    filtered = [(ts, value) for ts, value in rows if (parsed := parse_time(ts)) and cutoff <= parsed <= now + timedelta(days=2)]
    filtered.sort(key=lambda x: parse_time(x[0]) or now)
    dates = [parse_time(ts) for ts, _ in filtered]
    numerics = [_number(v) for _, v in filtered]
    valid = [n for n in numerics if n is not None]
    ordered = sorted(dates)
    diffs = [(b-a).total_seconds() for a, b in zip(ordered, ordered[1:]) if a and b and b > a]
    median_step = statistics.median(diffs) if diffs else None
    gaps = sum(1 for diff in diffs if median_step and diff > median_step * 2.5)
    negative_steps = sum(1 for a, b in zip(numerics, numerics[1:]) if a is not None and b is not None and b < a)
    first, last = (ordered[0], ordered[-1]) if ordered else (None, None)
    result: dict[str, Any] = {
        'key': key, 'format_recognized': recognized, 'samples': len(filtered),
        'numeric_samples': len(valid), 'invalid_or_missing_samples': len(filtered)-len(valid),
        'first': first.isoformat() if first else None,
        'last': last.isoformat() if last else None,
        'days_with_samples': len(set(t.date() for t in dates if t)),
        'age_hours': round((now-last).total_seconds()/3600, 2) if last else None,
        'minimum': min(valid) if valid else None,
        'maximum': max(valid) if valid else None,
        'mean': round(statistics.fmean(valid), 5) if valid else None,
        'median_interval_s': round(median_step, 1) if median_step else None,
        'large_gaps': gaps,
        'descending_steps': negative_steps,
        'negative_values': sum(1 for n in valid if n < 0),
    }
    if not recognized:
        result['warning'] = 'Unbekanntes Antwortformat; Rohdaten liegen trotzdem im Export.'
    elif not filtered:
        result['warning'] = f'Keine Messwerte innerhalb der letzten {days} Tage.'
    elif len(valid) == 0:
        result['warning'] = 'Keine auswertbaren numerischen Werte.'
    return result, filtered


def _safe_name(key: str) -> str:
    """Portable, path-safe names; full original keys are preserved in the manifest."""
    import hashlib
    stem = ''.join(c if c.isalnum() and c in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' else '_' for c in key)[:55]
    return (stem or 'key') + '-' + hashlib.sha256(key.encode('utf-8')).hexdigest()[:10]


def _csv_bytes(rows: list[tuple[str, Any]]) -> bytes:
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(('timestamp', 'value'))
    for timestamp, value in rows:
        if isinstance(value, (list, dict)):
            value = json.dumps(value, ensure_ascii=False, separators=(',', ':'))
        writer.writerow((timestamp, value))
    return stream.getvalue().encode('utf-8-sig')


def _audit_section(base_url: str, section: str, keys: list[str], days: int, now: datetime,
                   fetch: Callable[[str, str], Any]) -> tuple[list[dict[str, Any]], list[tuple[str, bytes]]]:
    summaries: list[dict[str, Any]] = []
    exports: list[tuple[str, bytes]] = []
    def load(key: str) -> tuple[str, Any]:
        endpoint = '/v1/measurement/series' if section == 'measurement' else '/v1/prediction/series'
        return key, fetch(base_url, endpoint+'?'+urllib.parse.urlencode({'key': key}))
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {pool.submit(load, key): key for key in keys}
        for future in as_completed(futures):
            key = futures[future]
            try:
                _, response = future.result()
                summary, rows = summarize_series(key, response, days, now)
                if summary['format_recognized']:
                    exports.append((f'{section}/{_safe_name(key)}.csv', _csv_bytes(rows)))
                else:
                    exports.append((f'{section}/{_safe_name(key)}.json', json.dumps(response, ensure_ascii=False).encode('utf-8')))
            except Exception as exc:
                summary = {'key': key, 'samples': 0, 'warning': str(exc), 'error': True}
            summaries.append(summary)
    summaries.sort(key=lambda x: x['key'])
    exports.sort(key=lambda x: x[0])
    return summaries, exports


def create_audit(base_url: str, eos_config: dict[str, Any], directory: Path, *, days: int = 42,
                 now: datetime | None = None, fetch: Callable[[str, str], Any] = eos_get_json,
                 adapter_fields: tuple[str, ...] = ()) -> dict[str, Any]:
    """Audit only: read EOS channels and keep latest reports in HA config directory."""
    if days not in (7, 14, 42, 90):
        raise ValueError('Zeitfenster muss 7, 14, 42 oder 90 Tage betragen')
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    keys_meas = key_list(fetch(base_url, '/v1/measurement/keys'))
    keys_pred = key_list(fetch(base_url, '/v1/prediction/keys'))
    errors: list[str] = []
    try:
        db_stats = fetch(base_url, '/v1/admin/database/stats')
    except Exception as exc:
        db_stats = {'unavailable': str(exc)}
        errors.append(f'Datenbankstatistik nicht verfügbar: {exc}')
    meas, meas_files = _audit_section(base_url, 'measurement', keys_meas[:MAX_KEYS], days, now, fetch)
    pred, pred_files = _audit_section(base_url, 'prediction', keys_pred[:MAX_PREDICTION_KEYS], days, now, fetch)
    if len(keys_meas) > MAX_KEYS:
        errors.append(f'Nur erste {MAX_KEYS} von {len(keys_meas)} Messkanälen exportiert (Sicherheitsgrenze).')
    if len(keys_pred) > MAX_PREDICTION_KEYS:
        errors.append(f'Nur erste {MAX_PREDICTION_KEYS} von {len(keys_pred)} Prognosekanälen exportiert.')
    adapter = (eos_config.get('adapter') or {}) if isinstance(eos_config.get('adapter'), dict) else {}
    ha = adapter.get('homeassistant') if isinstance(adapter.get('homeassistant'), dict) else {}
    # Export intentionally excludes arbitrary EOS configuration fields (passwords, API tokens, etc.).
    mappings = {name: ha[name] for name in adapter_fields if name in ha}
    devices = eos_config.get('devices', {})
    if not isinstance(devices, dict):
        devices = {}
    configured_devices: dict[str, list[str]] = {}
    for category in ('batteries', 'electric_vehicles', 'inverters', 'home_appliances'):
        collection = devices.get(category, {})
        if isinstance(collection, dict):
            configured_devices[category] = sorted(str(k) for k in collection)
        elif isinstance(collection, list):
            configured_devices[category] = [str(item.get('device_id','')) for item in collection if isinstance(item, dict)]
        else:
            configured_devices[category] = []
    measurement_config = eos_config.get('measurement') if isinstance(eos_config.get('measurement'), dict) else {}
    configured_measurement_keys = {
        field: value for field, value in measurement_config.items()
        if (field.endswith('_key') or field.endswith('_keys'))
        and isinstance(value, (str, list)) and len(field) < 120
        and not any(word in field.lower() for word in ('password', 'secret', 'token', 'credential'))
    }
    device_values: dict[str, dict[str, dict[str, Any]]] = {}
    known_device_fields = {
        'capacity_wh', 'max_charge_power_w', 'max_power_w', 'min_charge_power_w',
        'min_soc_percentage', 'max_soc_percentage', 'charging_efficiency',
        'discharging_efficiency', 'battery_id', 'charge_rates',
        'max_ac_charge_power_w', 'consumption_wh', 'duration_h',
        'battery_profile', 'inverter_profile', 'profile_adjustment',
        'effective_nominal_capacity_wh', 'effective_nominal_power_w',
        'effective_max_charge_power_w', 'effective_max_discharge_power_w',
    }
    for category, collection in devices.items():
        if category not in configured_devices:
            continue
        if isinstance(collection, dict):
            device_values[category] = {
                str(device_id): {name: value for name, value in item.items()
                                 if name in known_device_fields}
                for device_id, item in collection.items() if isinstance(item, dict)
            }
    providers = {}
    for name in ('pvforecast', 'load', 'elecprice', 'feedintariff'):
        section = eos_config.get(name)
        if isinstance(section, dict):
            providers[name] = {'provider': section.get('provider')}
    ems = eos_config.get('ems')
    ems_overview = {name: ems[name] for name in ('mode', 'interval', 'startup_delay')
                    if isinstance(ems, dict) and name in ems}
    identifier = now.strftime('%Y%m%dT%H%M%SZ')
    manifest = {
        'format_version': 1, 'created_at': now.isoformat(), 'window_days': days,
        'api_mode': 'read_only', 'source': 'Akkudoktor EOS (local HA application)',
        'measurements_found': len(keys_meas), 'prediction_keys_found': len(keys_pred),
        'measurements_exported': len(meas), 'prediction_keys_exported': len(pred),
        'measurements': meas, 'predictions': pred, 'database_stats': db_stats,
        'device_ids': configured_devices, 'device_configuration': device_values,
        'homeassistant_bindings': mappings, 'measurement_configuration': configured_measurement_keys,
        'provider_configuration': providers, 'ems_configuration': ems_overview,
        'notes': [
            'Messreihe ist aus EOS gelesen, nicht notwendigerweise von EOS zur Optimierung genutzt.',
            'EOS stellt über diesen Mess-Endpunkt keine historischen Prognoseversionen bereit. Prognosen sind eine Momentaufnahme.',
            'Die ermittelten Lücken und Wertebereiche sind technische Hinweise, kein Beweis physikalischer Richtigkeit.',
            'Für den Vergleich mit HA muss ein separater Home-Assistant-Historienexport erstellt werden.',
        ],
        'warnings': errors,
    }
    directory.mkdir(parents=True, exist_ok=True)
    filename = f'eos-data-audit-{identifier}.zip'
    final_path = directory / filename
    tmp_path = directory / f'.{filename}.tmp'
    try:
        with zipfile.ZipFile(tmp_path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            archive.writestr('audit_manifest.json', json.dumps(manifest, ensure_ascii=False, indent=2, default=str))
            overview = io.StringIO()
            writer = csv.writer(overview)
            writer.writerow(('type', 'key', 'samples', 'numeric_samples', 'first', 'last', 'age_hours', 'minimum', 'maximum', 'large_gaps', 'warning'))
            for category, summaries in [('measurement', meas), ('prediction', pred)]:
                for item in summaries:
                    writer.writerow((category, *(item.get(k, '') for k in ('key','samples','numeric_samples','first','last','age_hours','minimum','maximum','large_gaps','warning'))))
            archive.writestr('overview.csv', overview.getvalue().encode('utf-8-sig'))
            for name, content in meas_files + pred_files:
                archive.writestr(name, content)
        if tmp_path.stat().st_size > MAX_ARCHIVE_BYTES:
            raise RuntimeError('EOS-Diagnose überschreitet 60 MB; reduziere das Zeitfenster')
        tmp_path.chmod(0o600)
        tmp_path.replace(final_path)
    finally:
        tmp_path.unlink(missing_ok=True)
    for older in sorted(directory.glob('eos-data-audit-*.zip'), reverse=True)[MAX_SAVED_ARCHIVES:]:
        older.unlink(missing_ok=True)
    result = {
        'created_at': manifest['created_at'], 'window_days': days, 'archive': filename,
        'archive_bytes': final_path.stat().st_size,
        'measurements_found': len(keys_meas), 'prediction_keys_found': len(keys_pred),
        'measurements': meas, 'predictions': pred, 'device_ids': configured_devices,
        'warnings': errors,
        'database_stats_available': 'unavailable' not in db_stats if isinstance(db_stats, dict) else bool(db_stats),
    }
    return result
