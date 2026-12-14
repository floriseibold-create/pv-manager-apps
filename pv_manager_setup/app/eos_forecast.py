"""Convert Home Assistant Solcast service responses for EOS PVForecastImport."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from collections.abc import Mapping
from statistics import median
import math
from typing import Any


def _parse_timestamp(value: Any) -> datetime | None:
    # Solcast service responses may contain native datetime objects; the
    # Home Assistant Actions editor serializes those to ISO strings.
    if isinstance(value, datetime):
        return value if value.tzinfo is not None else None
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def solcast_response_summary(value: Any) -> str:
    """Small, privacy-safe runtime diagnostics for HA's returned data shape.

    This intentionally logs NO forecast values and NO integration secrets.
    It distinguishes missing sequences from rejected row fields.
    """
    kind = type(value).__name__
    if isinstance(value, Mapping):
        keys = list(value)[:8]
        keys_text = ",".join(str(k)[:32] for k in keys)
        primary = value.get("data", value)
    else:
        keys_text = "-"
        primary = value
    primary_kind = type(primary).__name__
    primary_length = len(primary) if isinstance(primary, (list, tuple, Mapping)) else -1
    examples = []
    if isinstance(primary, (list, tuple)):
        examples = list(primary[:2])
    elif isinstance(primary, Mapping) and "period_start" in primary:
        examples = [primary]
    first_keys = ",".join(str(k)[:30] for k in list(examples[0])[:8]) if examples and isinstance(examples[0], Mapping) else "-"
    time_type = type(examples[0].get("period_start")).__name__ if examples and isinstance(examples[0], Mapping) else "-"
    return (f"typ={kind},keys=[{keys_text}],data_typ={primary_kind},"
            f"data_anzahl={primary_length},zeilen_felder=[{first_keys}],"
            f"zeitstempel_typ={time_type}")


def _forecast_candidates(value: Any) -> list[list[Mapping[str, Any]]]:
    candidates: list[list[Mapping[str, Any]]] = []
    # HA service responses can wrap an actual Solcast series in a dict, list
    # or tuple. Use Mapping so harmless immutable mapping wrappers also work.
    if isinstance(value, (list, tuple)):
        rows = [item for item in value if isinstance(item, Mapping)]
        if rows and sum(
            1 for item in rows if "period_start" in item and "pv_estimate" in item
        ) >= max(1, len(rows) // 2):
            candidates.append(rows)
        for item in value:
            candidates.extend(_forecast_candidates(item))
    elif isinstance(value, Mapping):
        for item in value.values():
            candidates.extend(_forecast_candidates(item))
    return candidates


def extract_solcast_points(value: Any) -> list[tuple[datetime, float]]:
    """Return the best combined Solcast series as timezone-aware watts.

    The Home Assistant service wraps its response differently across releases.
    We select one complete forecast list instead of summing nested lists, because
    the Solcast integration already combines all configured rooftop sites.
    """

    candidates = _forecast_candidates(value)
    if not candidates:
        return []
    best = max(candidates, key=len)
    points: dict[datetime, float] = {}
    for row in best:
        timestamp = _parse_timestamp(row.get("period_start"))
        try:
            power_kw = float(row.get("pv_estimate"))
        except (TypeError, ValueError):
            continue
        if timestamp is None or not math.isfinite(power_kw) or power_kw < 0:
            continue
        points[timestamp] = round(power_kw * 1000.0, 3)
    return sorted(points.items())


def build_eos_pvforecast_import(value: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build and validate EOS' DateTimeData payload for PVForecastImport."""

    points = extract_solcast_points(value)
    if len(points) < 2:
        raise ValueError(
            "Solcast lieferte weniger als zwei gültige Prognosewerte; "
            + solcast_response_summary(value)
        )
    deltas = [
        int((right[0] - left[0]).total_seconds())
        for left, right in zip(points, points[1:])
    ]
    interval_seconds = int(median(deltas))
    if interval_seconds <= 0 or any(delta != interval_seconds for delta in deltas):
        raise ValueError("Solcast-Prognose enthält Lücken oder unregelmäßige Zeitabstände")
    payload = {
        "start_datetime": points[0][0].isoformat(),
        "interval": f"{interval_seconds} seconds",
        "pvforecast_ac_power": [power_w for _timestamp, power_w in points],
    }
    stats = {
        "source": "Home Assistant Solcast",
        "rows": len(points),
        "numeric_values": len(points),
        "first_time": points[0][0].isoformat(),
        "last_time": points[-1][0].isoformat(),
        "interval_seconds": interval_seconds,
        "minimum_w": min(power for _timestamp, power in points),
        "maximum_w": max(power for _timestamp, power in points),
    }
    return payload, stats


def extract_eos_series_values(value: Any, key: str) -> list[float]:
    """Read numeric values from all EOS series response variants we support."""

    data = value.get("data") if isinstance(value, dict) and "data" in value else value
    if isinstance(data, dict) and isinstance(data.get(key), list):
        candidates = data[key]
    elif isinstance(data, dict) and isinstance(data.get("values"), list):
        candidates = data["values"]
    elif isinstance(data, list):
        candidates = data
    elif isinstance(data, dict):
        candidates = list(data.values())
    else:
        candidates = []

    result: list[float] = []
    for item in candidates:
        candidate = item.get(key) if isinstance(item, dict) else item
        if isinstance(candidate, (int, float)) and not isinstance(candidate, bool):
            result.append(float(candidate))
    return result


# EOS' GENETIC optimizer evaluates the current clock-hour, even if the
# Solcast refresh happens at xx:30. Keep the whole current hour available.
# Always use UTC to avoid a repeated/skipped local hour during DST changes.
def solcast_query_window(now: datetime, *, hours: int = 72) -> tuple[datetime, datetime]:
    if now.tzinfo is None:
        raise ValueError("Solcast-Abfrage benötigt eine Zeitzone")
    utc_now = now.astimezone(timezone.utc)
    start = utc_now.replace(minute=0, second=0, microsecond=0)
    return start, start + timedelta(hours=hours)


def validate_forecast_window(
    payload: dict[str, Any], now: datetime, *, hours: int = 24
) -> None:
    """Fail closed if the imported series cannot cover EOS' control horizon.

    The series is *power* in watts, and its first slot must cover the current
    whole clock-hour. Checking just that EOS returned two numbers could accept
    a stale or truncated forecast as a successful import.
    """
    start = _parse_timestamp(payload.get("start_datetime"))
    if start is None or now.tzinfo is None:
        raise ValueError("Solcast-Prognose benötigt gültige Zeitstempel")
    try:
        seconds = int(str(payload["interval"]).split()[0])
        watts = payload["pvforecast_ac_power"]
    except (ValueError, TypeError, KeyError, IndexError) as exc:
        raise ValueError("Solcast-Prognoseformat ist ungültig") from exc
    if seconds <= 0 or 3600 % seconds or not isinstance(watts, list) or not watts:
        raise ValueError("Solcast-Prognose hat ungültige Zeitauflösung")
    if any(
        isinstance(watt, bool)
        or not isinstance(watt, (int, float))
        or not math.isfinite(watt)
        or watt < 0
        for watt in watts
    ):
        raise ValueError("Solcast-Prognose enthält ungültige Leistungen")
    control_start, _ = solcast_query_window(now, hours=hours)
    start_utc = start.astimezone(timezone.utc)
    control_end = control_start + timedelta(hours=hours)
    last = start_utc + timedelta(seconds=(len(watts) - 1) * seconds)
    if start_utc > control_start or last < control_end - timedelta(seconds=seconds):
        raise ValueError(
            "Solcast-Prognose deckt die nächsten "
            f"{hours} Stunden ab Beginn der aktuellen Stunde nicht vollständig ab"
        )
    if (control_start - start_utc).total_seconds() % seconds:
        raise ValueError("Solcast-Prognose ist nicht auf EOS-Zeitschritte ausgerichtet")


def planning_contract(configuration: dict[str, Any]) -> tuple[str, int, int]:
    """Detect the live configuration contract, not the marketing version.

    OHMRAKEL42 (0.4.0rc4+) moved planning settings to optimization itself.
    Earlier 0.3/dev and 0.4rc1-3 use optimization.genetic. A horizon is
    expressed in slots, horizon_hours in hours; never interchange them.
    """
    optimization = configuration.get("optimization") or {}
    if not isinstance(optimization, dict):
        raise ValueError("unsupported_eos_optimization_config")
    algorithm = str(optimization.get("algorithm", "")).upper()
    if algorithm == "OHMRAKEL42" or ("interval_sec" in optimization and algorithm not in ("GENETIC", "GENETIC0")):
        family, settings = "OHMRAKEL42", optimization
    else:
        family, settings = "GENETIC", optimization.get("genetic") or {}
    if not isinstance(settings, dict):
        raise ValueError("unsupported_eos_optimization_config")
    interval = settings.get("interval_sec")
    horizon = settings.get("horizon")
    hours = settings.get("horizon_hours")
    if type(interval) is not int or interval not in (900, 3600):
        raise ValueError("unsupported_eos_interval_or_horizon")
    if hours is not None:
        if type(hours) is not int or hours <= 0 or hours * 3600 % interval:
            raise ValueError("unsupported_eos_interval_or_horizon")
        slots = hours * 3600 // interval
        if horizon is not None and (type(horizon) is not int or horizon != slots):
            raise ValueError("eos_inconsistent_horizon")
        horizon = slots
    if type(horizon) is not int or not 1 <= horizon <= 288 or horizon * interval > 72 * 3600:
        raise ValueError("unsupported_eos_interval_or_horizon")
    return family, interval, horizon


def planning_status(configuration: dict[str, Any]) -> dict[str, Any]:
    """Read-only capability summary for both setup and runtime diagnostics."""
    try:
        family, interval, horizon = planning_contract(configuration)
        return {"optimizer": family, "interval_seconds": interval, "horizon_slots": horizon,
                "horizon_hours": horizon * interval / 3600, "contract": "configured_post_v1"}
    except (ValueError, TypeError, AttributeError) as exc:
        return {"optimizer": None, "contract": "unknown_or_legacy", "error": str(exc)}


def genetic_control_hours(configuration: dict[str, Any]) -> int:
    """Legacy function name; accepts both generations of EOS configuration."""
    optimization = configuration.get("optimization") or {}
    if not isinstance(optimization, dict):
        raise ValueError("unsupported_eos_optimization_config")
    nested = optimization.get("genetic") or {}
    if "interval_sec" in optimization or str(optimization.get("algorithm", "")).upper() == "OHMRAKEL42" or (isinstance(nested,dict) and any(k in nested for k in ("interval_sec","horizon","horizon_hours"))):
        _, interval, horizon = planning_contract(configuration)
        return math.ceil(horizon * interval / 3600)
    # Old read-only EOS and absent configuration retain their historical default.
    hours = optimization.get('horizon_hours',24)
    return hours if type(hours) is int and 1 <= hours <= 72 else 24


def eos_forecast_coverage(
    series: Any, payload: dict[str, Any], now: datetime, *, hours: int = 24
) -> dict[str, Any]:
    """Compare EOS raw PV data by timestamp, separating control from optional tail.

    EOS requires unbroken values only in its GENETIC control horizon. The
    remaining imported forecast must not turn an otherwise valid transfer into
    an error. Distinguish missing points and changed points for diagnostics.
    """
    validate_forecast_window(payload, now, hours=hours)
    data = series.get("data") if isinstance(series, dict) else None
    observed: dict[datetime, float] = {}
    if isinstance(data, dict):
        for stamp, raw in data.items():
            parsed = _parse_timestamp(stamp)
            if (parsed is not None and isinstance(raw, (float, int))
                    and not isinstance(raw, bool) and math.isfinite(raw)):
                observed[parsed.astimezone(timezone.utc)] = float(raw)
    stamp_start = _parse_timestamp(payload["start_datetime"])
    assert stamp_start is not None
    stamp_start = stamp_start.astimezone(timezone.utc)
    seconds = int(str(payload["interval"]).split()[0])
    control_start, _ = solcast_query_window(now, hours=hours)
    control_end = control_start + timedelta(hours=hours)
    matched = {"control": 0, "tail": 0}
    expected = {"control": 0, "tail": 0}
    missing = {"control": [], "tail": []}
    changed = {"control": [], "tail": []}
    for index, value in enumerate(payload["pvforecast_ac_power"]):
        stamp = stamp_start + timedelta(seconds=index * seconds)
        if stamp < control_start:
            continue
        category = "control" if stamp < control_end else "tail"
        expected[category] += 1
        actual = observed.get(stamp)
        if actual is None:
            missing[category].append(stamp.isoformat())
        elif not math.isclose(actual, value, rel_tol=1e-5, abs_tol=0.1):
            changed[category].append(stamp.isoformat())
        else:
            matched[category] += 1
    return {
        "control_complete": (expected["control"] >= hours * 3600 // seconds
                             and matched["control"] == expected["control"]),
        "control_expected": expected["control"],
        "control_matched": matched["control"],
        "tail_expected": expected["tail"],
        "tail_matched": matched["tail"],
        "control_missing": missing["control"][:5],
        "control_changed": changed["control"][:5],
        "tail_missing_count": len(missing["tail"]),
        "tail_changed_count": len(changed["tail"]),
    }


def eos_forecast_matches(
    series: Any, payload: dict[str, Any], now: datetime, *, hours: int = 24
) -> bool:
    """Check the mandatory control horizon, not the optional forecast tail."""
    return eos_forecast_coverage(series, payload, now, hours=hours)["control_complete"]
