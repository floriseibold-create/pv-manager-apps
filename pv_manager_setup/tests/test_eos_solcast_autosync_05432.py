"""Regression tests for automatic EOS Solcast recovery and DST/hour edges.

No Home Assistant runtime required: bridge orchestration is exercised with a
minimal fake HA/EOS API, while forecast serialization uses the release modules.
"""
from __future__ import annotations

import ast
import asyncio
from datetime import datetime, timedelta, timezone
import importlib.util
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

ROOT = Path(__file__).resolve().parents[2]
FORECAST_FILE = ROOT / "custom_components/pv_manager/eos_forecast.py"
BRIDGE_FILE = ROOT / "custom_components/pv_manager/eos_bridge.py"
spec = importlib.util.spec_from_file_location("eos_forecast_solcast_tests", FORECAST_FILE)
forecast = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(forecast)


def solcast_payload(now: datetime, *, hours: int = 48, value_offset: float = 0.0):
    start, _ = forecast.solcast_query_window(now)
    return {
        "query": {
            "forecast": [
                {"period_start": (start + timedelta(minutes=30*i)).isoformat(),
                 "pv_estimate": 0.01 + value_offset + (i % 19) * 0.03}
                for i in range(hours * 2)
            ]
        }
    }


def raw_series(payload):
    begin = datetime.fromisoformat(payload["start_datetime"])
    seconds = int(payload["interval"].split()[0])
    return {"data": {
        (begin + timedelta(seconds=seconds*i)).isoformat(): value
        for i, value in enumerate(payload["pvforecast_ac_power"])
    }, "dtype": "float64", "tz": "Europe/Berlin"}


@pytest.mark.parametrize("fold", [0, 1])
def test_dst_fallback_queries_are_utc_monotonic_and_cover_current_hour(fold):
    berlin = ZoneInfo("Europe/Berlin")
    now = datetime(2026, 10, 25, 2, 40, tzinfo=berlin, fold=fold)
    start, end = forecast.solcast_query_window(now)
    assert start.tzinfo == timezone.utc
    assert start <= now.astimezone(timezone.utc) < start + timedelta(hours=1)
    assert (end-start).total_seconds() == 72 * 3600
    payload, stats = forecast.build_eos_pvforecast_import(solcast_payload(now))
    assert stats["interval_seconds"] == 1800
    forecast.validate_forecast_window(payload, now)
    assert forecast.eos_forecast_matches(raw_series(payload), payload, now)


def test_half_past_hour_missing_first_half_hour_fails_closed():
    now = datetime(2026, 10, 25, 18, 46, tzinfo=timezone.utc)
    good, _ = forecast.build_eos_pvforecast_import(solcast_payload(now))
    forecast.validate_forecast_window(good, now)
    bad = {**good, "start_datetime": (datetime.fromisoformat(good["start_datetime"]) + timedelta(minutes=30)).isoformat(),
           "pvforecast_ac_power": good["pvforecast_ac_power"][1:]}
    with pytest.raises(ValueError, match="aktuellen Stunde"):
        forecast.validate_forecast_window(bad, now)


def test_empty_partial_or_outdated_eos_data_requires_reupload():
    now = datetime(2026, 10, 25, 18, 41, tzinfo=timezone.utc)
    payload, _ = forecast.build_eos_pvforecast_import(solcast_payload(now))
    full = raw_series(payload)
    assert forecast.eos_forecast_matches(full, payload, now)
    assert not forecast.eos_forecast_matches({"data": {}}, payload, now)
    tail = {"data": dict(full["data"])}
    tail["data"][list(tail["data"])[-1]] += 50.0
    assert forecast.eos_forecast_matches(tail, payload, now)  # optional tail never blocks control
    assert forecast.eos_forecast_coverage(tail, payload, now)["tail_changed_count"] == 1
    partial = {"data": dict(list(full["data"].items())[:30])}
    assert not forecast.eos_forecast_matches(partial, payload, now)
    old = {"data": dict(full["data"])}
    old["data"][next(iter(old["data"]))] += 30.0
    assert not forecast.eos_forecast_matches(old, payload, now)
    # NaN must never pass read-back validation.
    broken = {"data": dict(full["data"])}
    broken["data"][next(iter(broken["data"]))] = float("nan")
    assert not forecast.eos_forecast_matches(broken, payload, now)


def bridge_fixture_class():
    """Compile precisely the production bridge async methods with HA stubs."""
    source = ast.parse(BRIDGE_FILE.read_text())
    bridge = next(x for x in source.body if isinstance(x, ast.ClassDef) and x.name == "EOSBridge")
    method_names = {
        "async_start", "async_sync_solcast_forecast", "_async_sync_solcast_forecast_unlocked",
        "_async_periodic_forecast_refresh", "_async_periodic_eos_health", "_eos_control_hours",
    }
    methods = [x for x in bridge.body if isinstance(x, (ast.AsyncFunctionDef, ast.FunctionDef)) and x.name in method_names]
    assert {x.name for x in methods} == method_names
    stub = ast.ClassDef(name="BridgeFixture", bases=[], keywords=[], body=methods, decorator_list=[])
    ns = {
        "PROFILE_SOLCAST": "solcast", "asyncio": asyncio,
        "async_track_time_interval": lambda hass, fn, period: hass.listeners.append((fn, period)) or (lambda: None),
        "timedelta": timedelta,
        "dt_util": SimpleNamespace(now=lambda: datetime(2026, 10, 25, 18, 44, tzinfo=timezone.utc)),
        "solcast_query_window": forecast.solcast_query_window,
        "build_eos_pvforecast_import": forecast.build_eos_pvforecast_import,
        "solcast_response_summary": forecast.solcast_response_summary,
        "validate_forecast_window": forecast.validate_forecast_window,
        "eos_forecast_matches": forecast.eos_forecast_matches,
        "eos_forecast_coverage": forecast.eos_forecast_coverage,
        "genetic_control_hours": forecast.genetic_control_hours,
        "hashlib": __import__("hashlib"), "json": __import__("json"),
        "ClientError": Exception,
        "HomeAssistantError": Exception,
        "_LOGGER": SimpleNamespace(warning=lambda *args: None, debug=lambda *args: None, info=lambda *args: None),
    }
    exec(compile(ast.fix_missing_locations(ast.Module(body=[stub], type_ignores=[])), "eos_bridge_fixture", "exec"), ns)
    return ns["BridgeFixture"]


class FakeHass:
    def __init__(self, response):
        self.listeners = []
        self.tasks = []
        self.services = self
        self.response = response
    def async_create_task(self, coroutine, name):
        task = asyncio.create_task(coroutine, name=name)
        self.tasks.append((task, name))
        return task
    def has_service(self, domain, service):
        return (domain, service) == ("solcast_solar", "query_forecast_data")
    async def async_call(self, domain, service, params, blocking, return_response):
        assert domain == "solcast_solar" and service == "query_forecast_data"
        assert datetime.fromisoformat(params["start_date_time"]).minute == 0
        assert blocking and return_response
        return self.response


async def setup_bridge(now):
    cls = bridge_fixture_class()
    bridge = cls()
    bridge.entry = SimpleNamespace(runtime_data=None)
    bridge.enabled = False  # legacy device-configuration writer remains disabled
    bridge.forecast_profile = "solcast"
    bridge.planner_mode = "off"  # test independent startup, no plan-read dependency
    bridge.status = SimpleNamespace(
        state="disabled", last_error=None, planner_state="off", forecast_state="waiting",
        forecast_last_error=None, forecast_last_sync_at=None, forecast_rows=0,
        forecast_first_time=None, forecast_last_time=None,
        base_url=None, eos_started_at=None,
    )
    bridge._forecast_refresh_lock = asyncio.Lock()
    bridge._unsub_forecast_listener = None
    bridge._forecast_refresh_task = None
    bridge._unsub_eos_health_listener = None
    bridge._eos_boot_marker = None
    bridge._last_verified_forecast_hash = None
    bridge._last_signature = None
    bridge._signature = lambda snapshot: "sig"
    bridge.hass = FakeHass(solcast_payload(now))
    bridge._optimization_config = {}
    bridge._optimization_solution = {}
    bridge._discover_eos = lambda: asyncio.sleep(0, result=("http://eos", {}, {"pvforecast": {"provider": "PVForecastImport"}}))
    bridge.store = {}
    bridge.puts = 0
    async def request(base, method, path, payload=None):
        if method == "GET":
            assert "pvforecast_ac_power" in path
            return {"data": dict(bridge.store)}
        assert method == "PUT" and path == "/v1/prediction/import/PVForecastImport"
        bridge.puts += 1
        bridge.store = raw_series(payload)["data"]
        return {}
    bridge._request_json = request
    await bridge.async_start(SimpleNamespace())
    await asyncio.gather(*(task for task, _ in bridge.hass.tasks))
    return bridge


def test_autosync_runs_despite_disabled_legacy_bridge_and_recovers_after_restart():
    async def check():
        now = datetime(2026, 10, 25, 18, 44, tzinfo=timezone.utc)
        bridge = await setup_bridge(now)
        assert [name for _, name in bridge.hass.tasks] == ["pv_manager_eos_solcast_initial_sync"]
        assert len(bridge.hass.listeners) == 2
        assert bridge.hass.listeners[0][1] == timedelta(minutes=5)
        assert bridge.hass.listeners[1][1] == timedelta(minutes=1)
        assert bridge.status.forecast_state == "connected"
        assert bridge.puts == 1
        assert await bridge.async_sync_solcast_forecast()
        assert bridge.puts == 1  # idempotent refresh
        bridge.store.clear()  # EOS restarted: in-memory provider series gone
        # The configured periodic HA callback, not a manual UI action, repairs it.
        await bridge.hass.listeners[0][0](now)
        assert bridge.status.forecast_state == "connected"
        assert bridge.puts == 2  # automatic repopulation
        bridge.hass.response = solcast_payload(now, value_offset=0.02)
        assert await bridge.async_sync_solcast_forecast()
        assert bridge.puts == 3  # new Solcast forecast delivered
        assert bridge.status.forecast_last_error is None
    asyncio.run(check())


def test_bad_import_readback_reports_error_not_connected():
    async def check():
        bridge = await setup_bridge(datetime(2026, 10, 25, 18, 44, tzinfo=timezone.utc))
        original = bridge._request_json
        async def broken_request(base, method, path, payload=None):
            if method == "GET":
                return {"data": {}}
            return await original(base, method, path, payload)
        bridge._request_json = broken_request
        result = await bridge.async_sync_solcast_forecast()
        assert not result
        assert bridge.status.forecast_state == "error"
        assert "Steuerhorizont unvollständig" in bridge.status.forecast_last_error
    asyncio.run(check())


def test_96_half_hour_points_truncated_at_optional_tail_is_valid_for_control():
    now = datetime(2026, 10, 26, 13, 35, tzinfo=timezone.utc)
    payload, _ = forecast.build_eos_pvforecast_import(solcast_payload(now, hours=48))
    full = raw_series(payload)
    # Expected Solcast coverage is 48 h from the 13:00 UTC slot, but EOS readback
    # has its three final 30-minute samples missing (matches field diagnosis).
    raw = dict(list(full["data"].items())[:-3])
    coverage = forecast.eos_forecast_coverage({"data": raw}, payload, now)
    assert coverage["control_complete"] is True
    assert (coverage["control_matched"], coverage["control_expected"]) == (48, 48)
    assert coverage["tail_missing_count"] == 3
    assert forecast.eos_forecast_matches({"data": raw}, payload, now)
    # A single missing slot inside the required control horizon still fails.
    raw.pop(list(raw.keys())[12])
    assert not forecast.eos_forecast_matches({"data": raw}, payload, now)


def test_control_horizon_uses_eos_slot_configuration():
    cls = bridge_fixture_class()
    assert cls._eos_control_hours({"optimization": {"genetic": {"horizon": 96, "interval_sec": 900}}}) == 24
    assert cls._eos_control_hours({"optimization": {"genetic": {"horizon": 36, "interval_sec": 3600}}}) == 36
    assert cls._eos_control_hours({}) == 24


@pytest.mark.parametrize("sequence_type", [list, tuple])
def test_solcast_service_response_list_or_tuple_is_ingested(sequence_type):
    """HA returns Solcast service response as {'data': tuple(...)} in production."""
    now = datetime(2026, 11, 1, 11, 52, tzinfo=timezone.utc)
    query_start, _ = forecast.solcast_query_window(now)
    rows = [
        {"period_start": (query_start + timedelta(minutes=30 * i)).isoformat(),
         "pv_estimate": round(0.1 + (i % 12) * 0.06, 3)}
        for i in range(96)
    ]
    response = {"data": sequence_type(rows)}
    payload, stats = forecast.build_eos_pvforecast_import(response)
    assert stats["rows"] == 96
    assert stats["interval_seconds"] == 1800
    assert payload["pvforecast_ac_power"][0] == 100.0
    forecast.validate_forecast_window(payload, now, hours=24)


def test_solcast_tuple_response_with_insufficient_rows_rejected():
    response = {"data": ({"period_start": "2026-11-01T10:00:00+00:00",
                           "pv_estimate": 0.2},)}
    with pytest.raises(ValueError, match="weniger als zwei"):
        forecast.build_eos_pvforecast_import(response)
