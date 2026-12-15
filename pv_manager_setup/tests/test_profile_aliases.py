from pathlib import Path
import base64
import csv
import sys
import zipfile
from xml.etree import ElementTree as ET

import pytest
import yaml

APP = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP))
from profile_aliases import ImportProfiles
from config_import import preview_import


def test_huawei_roles_and_legacy_aliases():
    c = ImportProfiles()
    p = {"huawei_solar": "inverter", "huawei_luna2000_battery": "battery"}
    for t in ("huawei-sun2000-hybrid", "huawei-sun2000", "huawei-dongle-powersensor"):
        assert c.resolve(t, "inverter", p).profile == "huawei_solar"
        assert c.resolve(t, "battery", p).profile == "huawei_luna2000_battery"
    assert c.resolve("huawei-sun2000-inverter", "battery", p).profile == ""
    assert c.resolve("huawei-emma", "inverter", p).profile == ""
    assert c.resolve("huawei-sun2000-hybrid", "inverter", p).transport == "modbus"


def test_ambiguous_never_preselected_even_when_only_one_profile_available():
    c = ImportProfiles()
    p = {"goodwe": "inverter", "goodwe_esa": "inverter"}
    m = c.resolve("goodwe-hybrid", "inverter", p)
    assert not m.profile and m.candidates == ("goodwe", "goodwe_esa")
    assert not c.resolve("goodwe-hybrid", "inverter", {"goodwe": "inverter"}).profile


@pytest.mark.parametrize("name,kind,pid", [
    ("go-e-v3", "wallbox", "go_echarger"),
    ("sungrow", "inverter", "sungrow_sh"),
    ("sungrow-hybrid", "battery", "sungrow_sbr_via_sh"),
    ("tesla", "vehicle", "tesla_fleet"),
    ("cardata", "vehicle", "bmw_cardata_vehicle"),
    ("openwb-2.0", "wallbox", "openwb"),
    ("rct-power", "battery", "rct_power_battery"),
])
def test_exact_alias_and_kind_gate(name, kind, pid):
    c = ImportProfiles()
    assert c.resolve(name, kind, {pid: kind}).profile == pid
    assert not c.resolve(name, kind, {pid: "different"}).candidates
    assert not c.resolve(name+"-unknown", kind, {pid: kind}).candidates


def test_ocpp_and_thermal_are_review_only():
    c = ImportProfiles()
    assert c.resolve("ocpp-huawei", "wallbox", {"ocpp":"wallbox"}).candidates == ("ocpp",)
    assert not c.resolve("ocpp-huawei", "wallbox", {"ocpp":"wallbox"}).profile
    assert c.charger_kinds("nibe-s-series") == ("heat_pump",)
    assert c.requires_review("charger", "mypv-ac-thor")


def test_unknown_devices_and_transport_safety():
    doc = {"meters": [
        {"name":"PV", "template":"huawei-sun2000-hybrid", "usage":"pv", "host":"192.0.2.1","modbus":"tcpip","port":6607,"id":1},
        {"name":"RCT", "template":"rct-power", "usage":"pv", "host":"192.0.2.2","modbus":"tcpip","port":8899},
        {"name":"Grid", "template":"huawei-sun2000-hybrid", "usage":"grid","host":"192.0.2.1"},
        {"name":"Unknown", "template":"made-up", "usage":"pv","host":"192.0.2.3","modbus":"tcpip"},
    ], "chargers":[{"name":"Heat","template":"nibe-s-series"},{"name":"Heater","template":"mypv-ac-thor"}]}
    p = {"huawei_solar":"inverter","rct_power":"inverter","nibe_heatpump":"heat_pump"}
    r = preview_import("evcc", {"yaml":base64.b64encode(yaml.safe_dump(doc).encode()).decode()}, p)
    by_name = {d["name"]:d for d in r["devices"]}
    assert by_name["PV"]["connection"]["port"] == 6607
    assert by_name["PV"]["connection_profile"] == "huawei_solar"
    assert "connection" not in by_name["RCT"] and by_name["RCT"]["facts"]["port"] == 8899
    assert by_name["Unknown"]["profile_match"] == "unmapped" and "connection" not in by_name["Unknown"]
    assert by_name["Heat"]["kind"] == "heat_pump" and not by_name["Heat"]["profile"]
    assert {"Grid","Heater"} <= {d["name"] for d in r["review"]}


def test_xml_references_and_audit_match_shipped_payload():
    root = Path(__file__).resolve().parents[1]
    payload = root / "rootfs/opt/pv_manager/pv_manager_payload.zip"
    profiles = {}
    with zipfile.ZipFile(payload) as z:
        for name in z.namelist():
            if name.startswith("custom_components/pv_manager/profiles/") and name.endswith(".xml"):
                p = ET.fromstring(z.read(name))
                if p.get("id"):
                    profiles[p.get("id")] = p.get("kind")
    c = ImportProfiles()
    assert len(profiles) >= 227
    aliases = [a for group in c.aliases.values() for a in group]
    assert len(aliases) == 308
    assert len({a.profile for a in aliases}) == 123
    assert all(profiles.get(a.profile) == a.kind for a in aliases)
    with (root/"evcc-coverage.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 519
    assert len({(r["category"],r["template_file"]) for r in rows}) == len(rows)
    paths = {f'templates/definition/{r["category"]}/{r["template_file"]}.yaml':r for r in rows}
    assert all(a.upstream_file in paths for a in aliases)
    for path, row in paths.items():
        subset = [a for a in aliases if a.upstream_file == path]
        assert set(filter(None,row["profile_candidates"].split(";"))) == {a.profile for a in subset}
        expected = "unmapped" if not subset else "reviewed_mapping" if any(a.selection=="auto" for a in subset) else "manual_review_only"
        assert row["status"] == expected
