"""EOS 0.3 map-backed device API and legacy EOS list compatibility."""
import importlib.util
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

APP = Path(__file__).parents[1] / "app"
sys.path.insert(0, str(APP))
spec = importlib.util.spec_from_file_location("pv_setup_server_eos_tests", APP / "server.py")
server = importlib.util.module_from_spec(spec)
assert spec.loader
sys.modules[spec.name] = server
spec.loader.exec_module(server)


def _schema(shape):
    return {"collections": {k: {"format": shape} for k in server.EOS_DEVICE_COLLECTIONS}}


def _old_devices():
    return {"devices": {name: [] for name in server.EOS_DEVICE_COLLECTIONS}}


def _new_devices():
    return {"devices": {name: {} for name in server.EOS_DEVICE_COLLECTIONS}}


def test_new_map_readback_and_legacy_draft():
    live = {"devices": {
        "batteries": {"bat1": {"device_id": "bat1", "capacity_wh": 6400, "measurement_keys": ["b1_soc"]}},
        "electric_vehicles": {}, "inverters": {}, "home_appliances": {},
    }}
    cleaned = server._clean_eos_devices(live["devices"])
    assert cleaned["batteries"] == [{"device_id": "bat1", "capacity_wh": 6400}]
    assert server._eos_device_summary(live["devices"])["batteries"] == 1
    assert server._eos_devices_as_lists(live["devices"])["batteries"][0]["device_id"] == "bat1"
    assert server._all_measurement_keys(live) == {"b1_soc"}


@pytest.mark.parametrize("shape", ["list", "map"])
def test_native_write_shape_and_readback(shape):
    previous = _new_devices() if shape == "map" else _old_devices()
    draft = {"batteries": [{"device_id": "bat1", "capacity_wh": 6400, "max_charge_power_w": 3000}]}
    config = {"devices": {k: ({} if shape == "map" else []) for k in server.EOS_DEVICE_COLLECTIONS}}
    calls = []
    def fake(_base, method, path, data=None, timeout=10):
        assert method == "PUT"
        calls.append((path, data))
        key = path.rsplit("/", 1)[-1]
        config["devices"][key] = data
        return {"devices": dict(config["devices"])}
    with patch.object(server, "_plain_http_json", fake):
        result = server._put_eos_devices_exact(
            "http://localhost:8503", draft, schema=_schema(shape), current=previous
        )
    value = calls[0][1]
    if shape == "map":
        assert isinstance(value, dict)
        assert value["bat1"]["device_id"] == "bat1"
        assert calls[2][1] == {}
    else:
        assert isinstance(value, list)
        assert value[0]["device_id"] == "bat1"
        assert calls[2][1] == []
    assert server._verify_eos_device_write(server._clean_eos_devices(draft), result) == []


def test_id_paths_and_legacy_index_remap():
    before = {"devices": {"batteries": [
        {"device_id": "other"}, {"device_id": "to_remove"},
    ]}}
    after = {"devices": {"batteries": {"other": {"device_id": "other"}}}}
    paths = {
        "devices/batteries/0/capacity_wh": "sensor.foreign",
        "devices/batteries/1/capacity_wh": "sensor.removed",
    }
    assert server._remap_eos_config_bindings(paths, before, after, set()) == {
        "devices/batteries/other/capacity_wh": "sensor.foreign",
    }
    assert server._direct_eos_config_value(
        {"batteries": {"other": {"device_id": "other", "capacity_wh": 7000}}},
        "devices/batteries/other/capacity_wh",
    ) == (True, 7000)


def test_shape_unknown_fail_closed():
    with pytest.raises(RuntimeError, match="Geräteschema"):
        server._eos_device_format("batteries", schema={"collections": {}}, current={"devices": {"batteries": None}})


def test_pydantic3_openapi_map_detection():
    result = {"components": {"schemas": {
        "DevicesCommonSettings-Input": {"properties": {k: {
            "anyOf": [{"type": "object", "additionalProperties": {"$ref": "#/components/schemas/BatteriesCommonSettings"}}, {"type": "null"}],
        } for k in server.EOS_DEVICE_COLLECTIONS}},
        "BatteriesCommonSettings": {"properties": {"device_id": {"type": "string"}, "capacity_wh": {"type": "integer"}}},
    }}}
    with patch.object(server, "_plain_http_json", return_value=result):
        parsed = server._eos_schema_info("http://eos")
    assert parsed["collections"]["batteries"]["format"] == "map"
    assert parsed["collections"]["batteries"]["fields"]["capacity_wh"]["type"] == "integer"


def test_bridge_merge_and_stable_paths_for_new_eos():
    """Exercise real bridge methods without importing Home Assistant runtime."""
    import ast
    from typing import Any
    from types import SimpleNamespace
    src = (APP.parents[1] / "custom_components" / "pv_manager" / "eos_bridge.py").read_text()
    root = ast.parse(src)
    items_fn = next(x for x in root.body if isinstance(x, ast.FunctionDef) and x.name == "_eos_items")
    cls = next(x for x in root.body if isinstance(x, ast.ClassDef) and x.name == "EOSBridge")
    names = {"_merge_devices", "_managed", "_writable_device", "_remap_existing_config_paths"}
    methods = [x for x in cls.body if isinstance(x, ast.FunctionDef) and x.name in names]
    stub = ast.ClassDef(name="BridgeUnderTest", bases=[], keywords=[], body=methods, decorator_list=[])
    ns = {"Any": Any, "EOS_MANAGED_PREFIX": "pv_manager_", "eos_compat": server.eos_compat}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[items_fn, stub], type_ignores=[])), "bridge_fixture", "exec"), ns)
    bridge = ns["BridgeUnderTest"]()
    bridge.status = SimpleNamespace(eos_version="0.3.0.dev2610201560628681")
    old = {"devices": {"batteries": {
        "foreign": {"device_id": "foreign", "capacity_wh": 12345},
        "pv_manager_bat": {"device_id": "pv_manager_bat", "capacity_wh": 5000},
    }, "electric_vehicles": {}, "inverters": {}, "home_appliances": {}}}
    payload = {"devices": {"batteries": [{"device_id": "pv_manager_bat", "capacity_wh": 6400}]}}
    merged = bridge._merge_devices(old, payload)
    assert isinstance(merged["batteries"], dict)
    assert set(merged["batteries"]) == {"foreign", "pv_manager_bat"}
    assert merged["batteries"]["pv_manager_bat"]["capacity_wh"] == 6400
    assert merged["max_batteries"] == 2
    assert bridge._remap_existing_config_paths(
        {"devices/batteries/foreign/capacity_wh": "sensor.foreign_capacity"}, old,
        {"devices": merged}, set(),
    ) == {"devices/batteries/foreign/capacity_wh": "sensor.foreign_capacity"}


def test_profile_api_staging_readback_and_live_config_paths():
    compat = server.eos_compat
    draft = {"batteries": [{"device_id": "pv_manager_bat", "capacity_wh": 6400, "max_charge_power_w": 3000, "charging_efficiency": .92}],
             "electric_vehicles": [{"device_id": "pv_manager_ev", "capacity_wh": 60000, "max_charge_power_w": 11000, "min_charge_power_w": 690, "charge_rates": [0, .5, 1]}],
             "inverters": [{"device_id": "pv_manager_inv", "max_power_w": 5000, "battery_id": "pv_manager_bat", "ac_to_dc_efficiency": 0}]}
    schema = _schema('map')
    for c in ('batteries', 'electric_vehicles', 'inverters'):
        schema['collections'][c]['fields'] = {'profile_adjustment': {}}
    config = _new_devices()
    def fake(base, method, path, data=None, timeout=10):
        config['devices'][path.rsplit('/',1)[1]] = data
        return config
    with patch.object(server, '_plain_http_json', fake):
        result = server._put_eos_devices_exact('http://eos', draft, schema=schema, current=config)
    b = result['devices']['batteries']['pv_manager_bat']
    e = result['devices']['electric_vehicles']['pv_manager_ev']
    inv = result['devices']['inverters']['pv_manager_inv']
    assert b['profile_adjustment'] == {'nominal_capacity_wh': 6400, 'max_charge_power_w': 3000}
    assert 'charging_efficiency' not in b and 'capacity_wh' not in b
    assert e['profile_adjustment']['nominal_capacity_wh'] == 60000
    assert e['charge_rates'] == [0,.5,1]
    assert inv['profile_adjustment'] == {'nominal_power_w': 5000, 'max_ac_charge_power_w': 0}
    b['profile_adjustment']['full_charge_interval_days'] = None
    b['effective_nominal_capacity_wh'] = 6400
    assert server._verify_eos_device_write(draft, result) == []
    assert server._direct_eos_config_value(draft, 'devices/batteries/pv_manager_bat/profile_adjustment/nominal_capacity_wh') == (True, 6400)
    assert compat.binding_field('batteries','capacity_wh',b) == 'profile_adjustment/nominal_capacity_wh'
    b['profile_adjustment']['nominal_capacity_wh'] = 8000
    assert server._verify_eos_device_write(draft, result)
    b['profile_adjustment']['nominal_capacity_wh'] = 6400
    b['effective_nominal_capacity_wh'] = None
    assert server._verify_eos_device_write(draft, result)


def test_profile_draft_edits_preserve_native_profile_and_legacy_cost():
    compat = server.eos_compat
    live = {'device_id':'x', 'battery_profile':'custom', 'profile_adjustment':{'nominal_capacity_wh':6400,'max_discharge_power_w':2700},'effective_nominal_capacity_wh':6400,'levelized_cost_of_storage_amt_kwh':.04}
    item = compat.draft('batteries',live)
    item['capacity_wh'] = 12800
    item = server._clean_eos_devices({'batteries':[item]})['batteries'][0]
    result = compat.native('batteries',item,True)
    assert result['profile_adjustment'] == {'nominal_capacity_wh':12800,'max_discharge_power_w':2700}
    assert result['battery_profile'] == 'custom'
    assert result['levelized_cost_of_storage_amt_kwh'] == .04
    assert 'effective_nominal_capacity_wh' not in result
    assert compat.clean_bindings({'config_entity_ids':{'a':'','b':'sensor.b','c':None},'load_emr_entity_ids':['','sensor.x']}) == {'config_entity_ids':{'b':'sensor.b'},'load_emr_entity_ids':['sensor.x']}
    assert compat.measurement_fields({'device_id':'x','measurement_keys':['x-soc-factor']})['measurement_key_soc_factor']=='x-soc-factor'


def test_profile_detection_from_openapi_even_with_empty_collections():
    spec = {'components':{'schemas':{'DevicesCommonSettings-Input':{'properties':{'batteries':{'anyOf':[{'type':'object','additionalProperties':{'$ref':'#/components/schemas/Battery'}},{'type':'null'}]}}},'Battery':{'properties':{'profile_adjustment':{'type':'object'}}}}}}
    fields = server.eos_compat.schema_fields(spec,'batteries')
    assert server.eos_compat.uses_profiles('batteries',_new_devices(),fields)
    assert not server.eos_compat.uses_profiles('batteries',_new_devices(),{'capacity_wh':{}})


def test_setup_prefills_missing_values_without_overwriting_reviewed_or_hardware():
    devices = {"batteries": [{"device_id": "new", "capacity_wh": 6400, "charging_efficiency": .93},
                              {"device_id": "reviewed", "battery_profile": "vendor-profile", "capacity_wh": 12800}],
               "electric_vehicles": [{"device_id": "ev"}],
               "inverters": [{"device_id": "inv", "ac_to_dc_efficiency": 0, "max_power_w": 5000}]}
    result = server._prefill_eos_setup_defaults(devices)
    a, b = result['batteries']
    assert a['charging_efficiency'] == .93 and a['discharging_efficiency'] == .95
    assert a['levelized_cost_of_storage_kwh'] == 0
    assert a['capacity_wh'] == 6400 and 'max_charge_power_w' not in a
    assert 'charging_efficiency' not in b and 'discharging_efficiency' not in b
    assert result['electric_vehicles'][0]['charging_efficiency'] == .95
    assert 'capacity_wh' not in result['electric_vehicles'][0]
    assert result['inverters'][0]['ac_to_dc_efficiency'] == 0
    assert result['inverters'][0]['dc_to_ac_efficiency'] == .95
    assert 'discharging_efficiency' in a['_eos_default_fields']


def test_efficiency_profile_write_keeps_thermal_limits_and_verifies_readback():
    from copy import deepcopy
    import urllib.error
    source = {'charge_efficiency': {'c_rate': [.05, .5], 'efficiency': [.98, .96]},
              'discharge_efficiency': {'c_rate': [.05, .5], 'efficiency': [.97, .96]},
              'charge_limit_crate': {'example': 'unchanged'}, 'technical_min_soc_percent': 5}
    inv = {'ac_to_dc_efficiency': {'load_fraction': [.1, 1], 'efficiency': [.9, .97]},
           'dc_to_ac_efficiency': {'load_fraction': [.1, 1], 'efficiency': [.9, .97]},
           'power_derating': {'temperature_degC': [45, 60], 'power_fraction': [1, .6]}}
    profiles = {'/v1/profile/battery/generic-lfp': deepcopy(source),
                '/v1/profile/inverter/generic-hybrid': deepcopy(inv)}
    writes = []
    def fake(base, method, path, data=None, timeout=10):
        if method == 'PUT':
            assert path not in profiles
            profiles[path] = deepcopy(data)
            writes.append(path)
        if path not in profiles:
            try:
                raise urllib.error.HTTPError(path, 404, 'missing', {}, None)
            except urllib.error.HTTPError as exc:
                raise RuntimeError('missing') from exc
        return deepcopy(profiles[path])
    schema = _schema('map')
    for c in ('batteries', 'electric_vehicles', 'inverters'):
        schema['collections'][c]['fields'] = {'profile_adjustment': {}}
    devices = {'batteries': [{'device_id': 'b', 'charging_efficiency': .95, 'discharging_efficiency': .95}],
               'electric_vehicles': [{'device_id': 'ev', 'charging_efficiency': .95, 'discharging_efficiency': .95}],
               'inverters': [{'device_id': 'i', 'ac_to_dc_efficiency': 0, 'dc_to_ac_efficiency': .95}]}
    with patch.object(server, '_plain_http_json', fake):
        names = server._prepare_eos_efficiency_profiles('http://eos', devices, schema, _new_devices())
        assert len(writes) == 2 and names[0] == names[1]
        b = devices['batteries'][0]
        assert 'charging_efficiency' not in b and b['battery_profile'] == names[0]
        assert profiles[writes[0]]['charge_efficiency']['efficiency'] == [.95, .95]
        assert profiles[writes[0]]['charge_limit_crate'] == source['charge_limit_crate']
        assert profiles[writes[1]]['ac_to_dc_efficiency'] == inv['ac_to_dc_efficiency']
        assert profiles[writes[1]]['power_derating'] == inv['power_derating']
        assert devices['inverters'][0]['max_ac_charge_power_w'] == 0
        assert profiles['/v1/profile/battery/generic-lfp'] == source
        server._expose_generated_profile_efficiencies('http://eos', devices)
        assert b['charging_efficiency'] == .95
        assert devices['inverters'][0]['ac_to_dc_efficiency'] == 0
        server._prepare_eos_efficiency_profiles('http://eos', devices, schema, _new_devices())
        assert len(writes) == 2  # reopening/reapplying is idempotent


def test_old_api_keeps_scalars_without_profile_requests():
    schema = _schema('list')
    schema['collections']['batteries']['fields'] = {'charging_efficiency': {}}
    devices = {'batteries': [{'device_id': 'b', 'charging_efficiency': .95}]}
    with patch.object(server, '_plain_http_json') as call:
        assert server._prepare_eos_efficiency_profiles('http://eos', devices, schema, _old_devices()) == []
        call.assert_not_called()
    assert devices['batteries'][0]['charging_efficiency'] == .95


def test_profile_failure_is_not_silently_ignored():
    schema = _schema('map')
    schema['collections']['batteries']['fields'] = {'profile_adjustment': {}}
    devices = {'batteries': [{'device_id': 'b', 'charging_efficiency': .95}]}
    with patch.object(server, '_plain_http_json', return_value={'wrong': True}):
        with pytest.raises(RuntimeError, match='Kurvenformat'):
            server._prepare_eos_efficiency_profiles('http://eos', devices, schema, _new_devices())
    assert 'battery_profile' not in devices['batteries'][0]


def test_ohmrakel_profile_adjustments_preserve_explicit_efficiencies_and_discharge():
    c=server.eos_compat
    cfg={'optimization':{'interval_sec':900,'horizon_hours':24},'devices':{}}
    assert c.uses_profiles('batteries',cfg)
    raw={'device_id':'bat','capacity_wh':6400,'max_charge_power_w':3000,'charging_efficiency':.95,'discharging_efficiency':.96,'max_discharge_power_w':2800,'levelized_cost_of_storage_kwh':.08}
    item=c.native('batteries',raw,True,ohmrakel=True)
    assert item['battery_profile']=='legacy-flat'
    assert item['profile_adjustment']=={'nominal_capacity_wh':6400,'max_charge_power_w':3000,'max_discharge_power_w':2800,'charge_efficiency':.95,'discharge_efficiency':.96}
    assert item['levelized_cost_of_storage_amt_kwh']==.08
    assert c.draft('batteries',item)['charging_efficiency']==.95
    assert c.binding_field('batteries','charging_efficiency',item,ohmrakel=True)=='profile_adjustment/charge_efficiency'
    assert c.native('batteries',raw,True)['profile_adjustment'].get('charge_efficiency') is None
    assert server._prepare_eos_efficiency_profiles('unused',{'batteries':[raw]}, {},cfg)==[]
    inv=c.native('inverters',{'device_id':'inv','max_power_w':5000,'ac_to_dc_efficiency':0,'dc_to_ac_efficiency':.99},True,ohmrakel=True)
    assert inv['profile_adjustment']['max_ac_charge_power_w']==0
    assert inv['profile_adjustment']['ac_to_dc_efficiency']==0
    assert inv['profile_adjustment']['dc_to_ac_efficiency']==.99
