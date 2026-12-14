from __future__ import annotations

import importlib.util
import ipaddress
from pathlib import Path
import sys

import pytest


APP_DIR = Path(__file__).resolve().parents[1] / "app"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))


def _load_server():
    name = "pv_manager_setup_server_test"
    spec = importlib.util.spec_from_file_location(name, APP_DIR / "server.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_shelly_discovery_accepts_only_em_gen4(monkeypatch):
    server = _load_server()
    monkeypatch.setattr(server, "_validate_scan_network", lambda value: ipaddress.ip_network("192.168.1.0/30"))
    monkeypatch.setattr(server, "_tcp_open", lambda host, port, timeout=0.12: True)

    def rpc(host, method, params=None, **kwargs):
        if method == "Shelly.GetDeviceInfo":
            if host.endswith(".1"):
                return {
                    "id": "shellyemg4-test",
                    "model": "S4EM-002CXCEU",
                    "gen": 4,
                    "auth_en": False,
                }
            return {"id": "other", "model": "OTHER", "gen": 4, "auth_en": False}
        if method == "Shelly.GetStatus":
            return {"em1:0": {}, "switch:0": {}}
        raise AssertionError(method)

    monkeypatch.setattr(server, "_shelly_rpc", rpc)
    result = server._discover_shelly_phase_switches()
    assert [item["host"] for item in result["results"]] == ["192.168.1.1"]
    assert result["results"][0]["components_verified"] is True


def test_install_secures_new_shelly_and_remembers_password(monkeypatch, tmp_path):
    server = _load_server()
    monkeypatch.setattr(server, "SHELLY_PHASE_SCRIPT_TEMPLATE", APP_DIR / "shelly_phase_switch.js")
    monkeypatch.setattr(server.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(server, "SHELLY_CREDENTIALS_FILE", tmp_path / "shelly_credentials.json")
    generated = "TestAutoPassword_234567"
    monkeypatch.setattr(server, "_generate_shelly_password", lambda length=24: generated)

    state = {
        "auth": False,
        "password": "",
        "script": None,
        "running": False,
        "enabled": False,
        "code": "",
    }
    code_rpc_modes = []

    def rpc(host, method, params=None, password="", timeout=5.0, method_endpoint=False):
        params = params or {}
        if method == "Shelly.GetDeviceInfo":
            return {
                "id": "shellyemg4-test",
                "model": "S4EM-002CXCEU",
                "gen": 4,
                "auth_en": state["auth"],
                "mac": "AABBCC",
            }
        if state["auth"] and password != state["password"]:
            raise RuntimeError("auth rejected")
        if method == "Shelly.GetStatus":
            return {"em1:0": {"current": 0, "act_power": 0}, "switch:0": {"output": False}}
        if method == "Script.List":
            scripts = [] if state["script"] is None else [{"id": 1, "name": server.SHELLY_PHASE_SCRIPT_NAME, "running": state["running"]}]
            return {"scripts": scripts}
        if method == "Script.Create":
            state["script"] = 1
            return {"id": 1}
        if method == "Script.PutCode":
            code_rpc_modes.append((method, method_endpoint))
            state["code"] = (state["code"] if params.get("append") else "") + params["code"]
            # Model the EM Gen4 2.0.1 behaviour seen in the field where the
            # intermediate acknowledgement can differ from the source count.
            return {"len": max(0, len(state["code"].encode("utf-8")) - 2)}
        if method == "Script.GetCode":
            code_rpc_modes.append((method, method_endpoint))
            raw = state["code"].encode("utf-8")
            offset = int(params.get("offset", 0) or 0)
            length = int(params.get("len", 960) or 960)
            piece = raw[offset:offset + length].decode("utf-8")
            return {"data": piece, "left": max(0, len(raw) - offset - len(piece.encode("utf-8")))}
        if method == "Script.SetConfig":
            state["enabled"] = True
            return {"restart_required": False}
        if method == "Script.Start":
            state["running"] = True
            return {}
        if method == "Script.Stop":
            state["running"] = False
            return {}
        if method == "Script.GetStatus":
            return {"running": state["running"], "errors": []}
        if method == "Script.PhaseStatus":
            return {"api_version": 3, "actual_mode": "1p", "l1_current_a": 0.0}
        if method == "Shelly.SetAuth":
            assert params["user"] == "admin"
            assert params["realm"] == "shellyemg4-test"
            assert len(params["ha1"]) == 64
            state["auth"] = True
            state["password"] = generated
            return {}
        raise AssertionError(method)

    monkeypatch.setattr(server, "_shelly_rpc", rpc)
    result = server._install_shelly_phase_script(
        {
            "host": "192.168.1.50",
            "secure_device": True,
            "installation_name": "Wallbox",
            "installation_key": "wallbox",
        }
    )

    assert result["security"]["auth_enabled"] is True
    assert result["security"]["generated_password"] is True
    assert result["wallbox_settings"]["phase_switch_shelly_password"] == generated
    assert state["running"] is True
    assert state["enabled"] is True
    assert len(state["code"]) > 1000
    assert code_rpc_modes
    assert all(method_endpoint for _, method_endpoint in code_rpc_modes)
    assert "Wallbox Schuppen" not in state["code"]
    stored = server._json_load(server.SHELLY_CREDENTIALS_FILE, {})
    assert stored["shellyemg4-test"]["password"] == generated
    assert server.SHELLY_CREDENTIALS_FILE.stat().st_mode & 0o777 == 0o600


def test_rendered_shelly_phase_script_stays_below_device_limit(monkeypatch):
    server = _load_server()
    monkeypatch.setattr(server, "SHELLY_PHASE_SCRIPT_TEMPLATE", APP_DIR / "shelly_phase_switch.js")
    code = server._render_shelly_phase_script({
        "installation_name": "W" * 80,
        "installation_key": "wallbox_" + "x" * 56,
        "max_switch_current_a": 0.5,
        "max_switch_power_w": 100,
        "zero_hold_seconds": 5,
        "minimum_hold_seconds": 180,
        "failsafe_seconds": 60,
    })
    assert len(code.encode("utf-8")) <= server.SHELLY_PHASE_SCRIPT_MAX_BYTES
    assert 'Script.addRpcHandler("SetPhaseMode"' in code
    assert 'Script.addRpcHandler("PhaseStatus"' in code
    assert 'Script.addRpcHandler("ResetPhaseFault"' in code
    assert 'loadIsSafeForSwitching()' in code
    assert 'MIN_SWITCH_INTERVAL_MS' in code
    assert 'COMMS_FAILSAFE_ENABLED' in code
    assert 'tag: "pv_phase"' not in code
    assert 'W' * 80 not in code
    assert 'INSTALLATION_NAME: "PV Wallbox"' in code


def test_shelly_sha256_digest_authorization(monkeypatch):
    server = _load_server()
    monkeypatch.setattr(server.secrets, "token_hex", lambda n=16: "0123456789abcdef0123456789abcdef")
    challenge = 'Digest realm="shellyemg4-test", nonce="abcdef123456", qop="auth", algorithm=SHA-256'
    header = server._shelly_digest_authorization(
        challenge,
        username="admin",
        password="Secret123",
        method="POST",
        uri="/rpc",
    )
    assert header.startswith("Digest ")
    assert 'algorithm=SHA-256' in header
    assert 'qop=auth' in header
    assert 'uri="/rpc"' in header
    assert 'response="' in header
    assert "Secret123" not in header


def test_stored_shelly_credential_can_be_explicitly_retrieved(monkeypatch, tmp_path):
    server = _load_server()
    monkeypatch.setattr(server, "SHELLY_CREDENTIALS_FILE", tmp_path / "shelly_credentials.json")
    server._remember_shelly_credential("192.0.2.132", "shellyemg4-test", "SavedSecret")
    result = server._shelly_credential_for_ui("192.0.2.132")
    assert result["host"] == "192.0.2.132"
    assert result["password"] == "SavedSecret"
    assert server.SHELLY_CREDENTIALS_FILE.stat().st_mode & 0o777 == 0o600

def test_setup_ui_mentions_shelly_minimum_firmware():
    html = (APP_DIR / "index.html").read_text(encoding="utf-8")
    assert "Firmware 2.0.0 oder neuer" in html
    assert "Getestet mit Firmware 2.0.1" in html



def test_custom_script_rpc_uses_method_specific_get(monkeypatch):
    server = _load_server()
    seen = {}

    def fake_open(request, *, password, timeout):
        seen['method'] = request.get_method()
        seen['url'] = request.full_url
        seen['data'] = request.data
        return b'{"api_version":3,"actual_mode":"1p","ready":true}'

    monkeypatch.setattr(server, '_shelly_open_json', fake_open)
    result = server._shelly_rpc(
        '192.0.2.132',
        'Script.PhaseStatus',
        {'id': 1},
        password='Secret123',
    )
    assert seen['method'] == 'GET'
    assert seen['data'] is None
    assert seen['url'] == 'http://192.0.2.132/rpc/Script.PhaseStatus?id=1'
    assert result['api_version'] == 3


def test_custom_script_set_mode_uses_get_query(monkeypatch):
    server = _load_server()
    seen = {}

    def fake_open(request, *, password, timeout):
        seen['method'] = request.get_method()
        seen['url'] = request.full_url
        return b'{"accepted":true}'

    monkeypatch.setattr(server, '_shelly_open_json', fake_open)
    result = server._shelly_rpc(
        '192.0.2.132',
        'Script.SetPhaseMode',
        {'id': 1, 'mode': '3p'},
        password='Secret123',
    )
    assert seen['method'] == 'GET'
    assert 'Script.SetPhaseMode?id=1&mode=3p' in seen['url']
    assert result['accepted'] is True


def test_commit_existing_pv_manager_plan_uses_config_flow(monkeypatch, tmp_path):
    server = _load_server()
    monkeypatch.setattr(server, 'PENDING_PLAN', tmp_path / 'pending_setup.json')
    plan = {'version': 2, 'wallboxes': [], 'inverters': [], 'batteries': [], 'heat_pumps': [], 'vehicles': []}
    monkeypatch.setattr(server, '_write_plan', lambda value: plan)
    monkeypatch.setattr(server, '_write_draft', lambda value: plan)
    monkeypatch.setattr(server, '_config_entries', lambda: [{'domain': 'pv_manager', 'entry_id': 'entry123'}])
    monkeypatch.setattr(server, '_flow_handlers', lambda: {'pv_manager'})
    calls = []

    def core(path, method='GET', payload=None, timeout=20.0):
        calls.append((path, method, payload))
        if path == 'config/config_entries/flow':
            return {'type': 'form', 'step_id': 'setup_assistant', 'flow_id': 'flow1'}
        if path == 'config/config_entries/flow/flow1':
            return {'type': 'abort', 'reason': 'reconfigure_successful'}
        raise AssertionError(path)

    monkeypatch.setattr(server, '_core_request', core)
    result = server._commit_pv_manager_plan(plan)
    assert result['committed'] is True
    assert result['entry_id'] == 'entry123'
    assert calls[0] == ('config/config_entries/flow', 'POST', {'handler': 'pv_manager'})
    assert calls[1] == ('config/config_entries/flow/flow1', 'POST', {'confirm': True})
