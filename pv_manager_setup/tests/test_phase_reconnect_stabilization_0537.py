from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COORD = ROOT / "custom_components" / "pv_manager" / "coordinator.py"
PHASE = ROOT / "custom_components" / "pv_manager" / "phase_control.py"


def test_phase_runtime_has_all_confirmation_and_reconnect_slots():
    tree = ast.parse(PHASE.read_text(encoding="utf-8"))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "PhaseSwitchRuntime")
    names = {n.target.id for n in cls.body if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)}
    assert {
        "electrically_confirmed_phases",
        "electrically_confirmed_at",
        "wallbox_reconnect_seen_at",
        "wallbox_reconnect_first_reported_at",
        "wallbox_reconnect_first_current_reported_at",
        "wallbox_reconnect_first_status_reported_at",
    } <= names


def test_post_reboot_is_ack_driven_with_180s_watchdog():
    src = COORD.read_text(encoding="utf-8")
    start = src.index("# Flow-controlled reconnect handshake")
    end = src.index("# The explicit selector lock", start)
    block = src[start:end]
    assert "_transport_timing(inputs).phase_reconnect_seconds" in block
    assert "_transport_timing(inputs).phase_electrical_confirm_seconds" in src
    assert "current_advanced" in block
    assert "status_advanced" in block
    assert "comm_advanced" in block
    assert "waiting_wallbox_reconnect_ack_" in block
    assert "phase_wallbox_reconnect_timeout" in block
    assert "45.0" not in block


def test_reconnect_state_is_cleared_with_phase_transaction():
    src = COORD.read_text(encoding="utf-8")
    block = src[src.index("def _clear_phase_switch_transaction"):src.index("@staticmethod", src.index("def _clear_phase_switch_transaction"))]
    assert "wallbox_reconnect_seen_at = None" in block
    assert "wallbox_reconnect_first_reported_at = None" in block
    assert "wallbox_reconnect_first_current_reported_at = None" in block
    assert "wallbox_reconnect_first_status_reported_at = None" in block
