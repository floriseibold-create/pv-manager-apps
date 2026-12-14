from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
COORD = (ROOT / "custom_components" / "pv_manager" / "coordinator.py").read_text(encoding="utf-8")
EXECUTOR = (ROOT / "custom_components/pv_manager/ev_session_executor.py").read_text(encoding="utf-8")
ACCESSOR = (ROOT / "custom_components" / "pv_manager" / "accessor.py").read_text(encoding="utf-8")
CHARGING = (ROOT / "custom_components" / "pv_manager" / "charging_state.py").read_text(encoding="utf-8")


def test_provider_ack_watchdogs_preserve_declared_xml_timings():
    timing = ET.parse(ROOT / "custom_components/pv_manager/profiles/tuya_dewall.xml").getroot().find("transportTiming")
    for attribute in ("startHandshakeSeconds", "phaseReconnectSeconds", "phaseElectricalConfirmSeconds", "communicationGraceSeconds"):
        assert float(timing.get(attribute)) == 180
    for field in ("start_handshake_seconds", "phase_reconnect_seconds", "phase_electrical_confirm_seconds", "communication_grace_seconds"):
        assert f".{field}" in COORD


def test_automatic_evse_first_path_has_no_fixed_lead():
    start = EXECUTOR.index("wallbox_lead_seconds=(")
    block = EXECUTOR[start:EXECUTOR.index("start_current =", start)]
    assert "coordinator._transport_timing(inputs).manual_lead_seconds" in block
    assert "if request.strategy is Strategy.MANUAL_SCHEDULE else 0.0" in block


def test_start_handshake_waits_for_independent_wallbox_acks():
    for state in (
        "start_wait_wallbox_release_ack",
        "start_wait_wallbox_start_ack",
        "start_wait_vehicle_start_ack",
        "start_wait_vehicle_release_ack",
        "start_wait_wallbox_target_ack",
    ):
        assert state in EXECUTOR
    assert "def _wallbox_current_ack" in COORD
    assert "def _wallbox_start_ack" in COORD
    assert "def _vehicle_start_ack" in COORD
    assert "def _vehicle_current_ack" in COORD


def test_confirmed_charge_survives_short_tuya_telemetry_gaps_only_for_accounting():
    assert "def confirmed_wallbox_telemetry_gap_holds_charging" in CHARGING
    assert "max_gap_seconds: float = 180.0" in CHARGING
    assert "wallbox_gap_hold" in ACCESSOR
    assert "max_gap_seconds=180.0" in ACCESSOR
    assert "phase-switch/zero-load safety proofs" in ACCESSOR

def test_provider_heartbeat_freshness_uses_declared_xml_timing():
    timing = ET.parse(ROOT / "custom_components/pv_manager/profiles/tuya_dewall.xml").getroot().find("transportTiming")
    assert float(timing.get("communicationMaxAgeSeconds")) == 180
    assert "communication_age_s <= profile.transport_timing.communication_max_age_seconds" in ACCESSOR
