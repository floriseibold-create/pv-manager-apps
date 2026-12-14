"""PV Manager 0.5.4.39: EOS restart and HA registry/availability event regressions."""
from __future__ import annotations

import ast
import asyncio
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace as NS

from test_eos_solcast_autosync_05432 import setup_bridge, solcast_payload

ROOT = Path(__file__).resolve().parents[2]


def test_eos_restart_detected_and_resynced_with_60s_health_probe():
    async def check():
        now = datetime(2026, 10, 25, 18, 44, tzinfo=timezone.utc)
        bridge = await setup_bridge(now)
        assert bridge.puts == 1
        bridge._eos_boot_marker = "2026-10-26T09:00:00Z"
        bridge.status.base_url = "http://eos"
        bridge.store.clear()  # EOS dropped in-memory import on restart
        request = bridge._request_json
        async def restarted(base, method, path, payload=None):
            if path == "/v1/health":
                return {"started_at": "2026-10-26T10:00:00Z", "status": "alive"}
            return await request(base, method, path, payload)
        bridge._request_json = restarted
        # The second listener runs once per minute, not the 5-min periodic one.
        await bridge.hass.listeners[1][0](now)
        assert bridge.puts == 2
        assert bridge.status.forecast_state == "connected"
        assert bridge.status.eos_started_at == "2026-10-26T10:00:00Z"
        assert bridge._eos_boot_marker == "2026-10-26T10:00:00Z"
        await bridge.hass.listeners[1][0](now)
        assert bridge.puts == 2
    asyncio.run(check())


def test_tail_truncated_by_eos_does_not_cause_retry_storm():
    async def check():
        now = datetime(2026, 10, 25, 18, 44, tzinfo=timezone.utc)
        bridge = await setup_bridge(now)
        request = bridge._request_json
        async def tail_truncated(base, method, path, payload=None):
            response = await request(base, method, path, payload)
            if method == "GET" and "prediction/series" in path:
                return {"data": dict(list(bridge.store.items())[:-3])}
            return response
        bridge._request_json = tail_truncated
        assert await bridge.async_sync_solcast_forecast()
        assert bridge.status.forecast_tail_missing == 3
        # Same forecast, same EOS boot: readback tail can remain truncated.
        assert await bridge.async_sync_solcast_forecast()
        assert bridge.puts == 1
        bridge.hass.response = solcast_payload(now, value_offset=0.02)
        assert await bridge.async_sync_solcast_forecast()
        assert bridge.puts == 2
        assert bridge.status.forecast_control_matched == bridge.status.forecast_control_expected
    asyncio.run(check())


def _events_fixture():
    source = ast.parse((ROOT / "custom_components/pv_manager/sensor_mapping_events.py").read_text())
    selected = [x for x in source.body if isinstance(x, ast.FunctionDef) and
                x.name in {"_watched_measurements", "register_mapping_event_watch"}]
    scheduled = []
    def call_later(_hass, _seconds, fn):
        holder = {"fn": fn, "cancelled": False}
        scheduled.append(holder)
        return lambda: holder.update(cancelled=True)
    env = {
        "EVENT_HOMEASSISTANT_STARTED": "ha_started",
        "EVENT_STATE_CHANGED": "state_changed",
        "EVENT_ENTITY_REGISTRY_UPDATED": "entity_registry_updated",
        "async_call_later": call_later,
        "_DEVICE_COLLECTIONS": ("inverters", "batteries", "wallboxes", "vehicles", "heat_pumps", "flexible_loads"),
        "_BAD": {"unknown", "unavailable", "none", ""},
    }
    exec(compile(ast.fix_missing_locations(ast.Module(body=selected, type_ignores=[])), "monitor_events_test", "exec"), env)
    return env, scheduled


def test_registry_events_coalesce_and_trigger_one_safe_audit():
    async def check():
        env, scheduled = _events_fixture()
        handlers = {}
        class Bus:
            def async_listen(self, name, fn):
                handlers[name] = fn
                return lambda: handlers.pop(name, None)
        class FakeHass:
            bus = Bus()
            def async_create_task(self, task, _name):
                return asyncio.create_task(task)
        hass = FakeHass()
        audits = []
        class Coord:
            config = {"inverters": [{"mappings": {"pv_power": "sensor.sungrow_pv"}}]}
            _mapping_monitor_checked_at = "older"
            _mapping_monitor_trigger = "periodic"
            async def async_request_refresh(self):
                audits.append(self._mapping_monitor_trigger)
        co = Coord()
        stop = env["register_mapping_event_watch"](hass, co)
        for _ in range(10):
            handlers["entity_registry_updated"](NS(data={"action": "update"}))
        assert len(scheduled) == 1
        scheduled[0]["fn"](None)
        await asyncio.sleep(0)
        assert audits == ["entity_registry_changed"]
        assert co._mapping_monitor_checked_at is None
        handlers["state_changed"](NS(data={"entity_id": "sensor.other", "old_state": NS(state="unavailable"), "new_state": NS(state="1")}))
        assert len(scheduled) == 1
        handlers["state_changed"](NS(data={"entity_id": "sensor.sungrow_pv", "old_state": NS(state="unavailable"), "new_state": NS(state="500")}))
        assert len(scheduled) == 2
        scheduled[1]["fn"](None)
        await asyncio.sleep(0)
        assert audits[-1] == "sensor_recovered"
        stop()
        assert handlers == {}
    asyncio.run(check())


def test_registry_stop_cancels_pending_wakeup():
    env, scheduled = _events_fixture()
    handlers = {}
    hass = NS(bus=NS(async_listen=lambda name, callback: handlers.setdefault(name, callback) and (lambda: None)))
    coord = NS(config={}, _mapping_monitor_checked_at=None, _mapping_monitor_trigger="periodic")
    stop = env["register_mapping_event_watch"](hass, coord)
    handlers["ha_started"](NS(data={}))
    assert len(scheduled) == 1
    stop()
    assert scheduled[0]["cancelled"]
