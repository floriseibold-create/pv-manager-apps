import base64
import json
import sqlite3
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
from config_import import preview_import

PROFILES = {'huawei_solar': 'inverter', 'huawei_luna2000_battery': 'battery', 'go_echarger': 'wallbox', 'tesla_fleet': 'vehicle'}


def encoded(data):
    return base64.b64encode(data).decode()


def config(doc):
    return {'yaml': encoded(yaml.safe_dump(doc).encode())}


def huawei(usage, name):
    return {'name': name, 'type': 'template', 'template': 'huawei-sun2000-hybrid', 'usage': usage, 'host': '192.0.2.10', 'port': 502, 'id': 1, 'modbus': 'tcpip'}


def db(rows):
    conn = sqlite3.connect(':memory:')
    try:
        conn.execute('CREATE TABLE configs (id INTEGER PRIMARY KEY, class INTEGER, type TEXT, value TEXT, title TEXT)')
        conn.executemany('INSERT INTO configs VALUES (?,?,?,?,?)', [(i,c,t,json.dumps(v),n) for i,c,t,v,n in rows])
        return {'db': encoded(conn.serialize())}
    finally:
        conn.close()


def test_huawei_roles_do_not_duplicate_inverters():
    result = preview_import('evcc', config({'meters': [huawei('grid','grid'), huawei('pv','pv'), {**huawei('battery','battery'), 'capacity': 10, 'minsoc': 15, 'maxsoc': 95}]}), PROFILES)
    assert [d['profile'] for d in result['devices']] == ['huawei_solar','huawei_luna2000_battery']
    assert len(result['review']) == 1
    assert result['devices'][0]['connection'] == {'host':'192.0.2.10','port':502,'unit':1,'source':'evcc_import','modbus_type':'tcp'}
    assert result['devices'][1]['battery_limits_suggestion'] == {'managed_min_soc':15,'managed_max_soc':95}
    assert 'managed_min_soc' not in result['devices'][1]


def test_hybrid_yaml_database_and_links():
    files = {**config({'site': {'meters': {'pv': ['db:7']}}, 'vehicles': [{'name':'car','type':'template','template':'tesla','password':'VERY_SECRET'}], 'loadpoints': [{'charger':'db:8','vehicle':'car','maxcurrent':16}]}), **db([(7,2,'template',{'template':'huawei-sun2000-hybrid','host':'192.0.2.10','id':1},'PV'),(8,1,'template',{'template':'go-e','token':'OTHER_SECRET'},'Charger')])}
    result = preview_import('evcc', files, PROFILES)
    by_kind = {d['kind']:d for d in result['devices']}
    assert by_kind['inverter']['profile'] == 'huawei_solar'
    assert by_kind['wallbox']['facts']['maxcurrent'] == 16
    assert by_kind['vehicle']['wallbox_id'] == by_kind['wallbox']['id']
    assert 'VERY_SECRET' not in json.dumps(result) and 'OTHER_SECRET' not in json.dumps(result)


def test_database_only():
    result = preview_import('evcc', db([(3,2,'template',huawei('pv','pv'),'PV'),(4,2,'template',huawei('battery','battery'),'Battery')]), PROFILES)
    assert {d['kind'] for d in result['devices']} == {'inverter','battery'}


def test_unknown_profile_and_serial_are_manual():
    result = preview_import('evcc', config({'meters':[{**huawei('pv','p'),'modbus':'rs485tcpip'}], 'chargers':[{'name':'custom','type':'custom','host':'192.0.2.20'}]}), PROFILES)
    assert 'connection' not in result['devices'][0]
    assert not result['devices'][1]['profile']
    assert 'connection' not in result['devices'][1]
    assert any('Serielle' in w for w in result['warnings'])


def test_missing_catalog_profile_is_not_fabricated():
    result = preview_import('evcc', config({'meters':[huawei('pv','p')]}), {})
    assert result['devices'][0]['profile'] == ''


def test_invalid_port_and_soc_are_not_imported():
    result = preview_import('evcc', config({'meters':[{**huawei('battery','b'),'port':99999,'minsoc':99,'maxsoc':20}]}), PROFILES)
    assert 'connection' not in result['devices'][0]
    assert 'battery_limits_suggestion' not in result['devices'][0]


@pytest.mark.parametrize('raw', [b'a: &a [1]\nb: *a', b'!!python/object/apply:os.system [echo unsafe]', b'not a map', b'password: SECRET\nmeters: ['])
def test_invalid_yaml_rejected_without_leaking_input(raw):
    with pytest.raises(ValueError) as err:
        preview_import('evcc', {'yaml':encoded(raw)}, PROFILES)
    assert 'SECRET' not in str(err.value)


def test_unknown_db_schema_rejected():
    conn = sqlite3.connect(':memory:')
    conn.execute('CREATE TABLE configs (id INTEGER, class INTEGER)')
    raw = conn.serialize()
    conn.close()
    with pytest.raises(ValueError, match='schema'):
        preview_import('evcc', {'db':encoded(raw)}, PROFILES)


def test_stable_ids_and_ambiguous_vehicle_link():
    files = config({'vehicles':[{'name':'car','template':'tesla'}], 'chargers':[{'name':'c1','template':'go-e'},{'name':'c2','template':'go-e'}], 'loadpoints':[{'charger':'c1','vehicle':'car'},{'charger':'c2','vehicle':'car'}]})
    a = preview_import('evcc', files, PROFILES)
    b = preview_import('evcc', files, PROFILES)
    assert a == b
    assert not any('wallbox_id' in d for d in a['devices'])


def test_invalid_source_and_binary():
    with pytest.raises(ValueError):
        preview_import('other', {}, PROFILES)
    with pytest.raises(ValueError):
        preview_import('evcc', {'db':encoded(b'wrong')}, PROFILES)


def test_disabled_yaml_and_database_devices_excluded():
    conn = sqlite3.connect(':memory:')
    conn.execute('CREATE TABLE configs (id INTEGER PRIMARY KEY, class INTEGER, type TEXT, value TEXT, disable INTEGER)')
    conn.execute('INSERT INTO configs VALUES (?,?,?,?,?)', (1, 2, 'template', json.dumps(huawei('pv','p')), 1))
    raw = conn.serialize()
    conn.close()
    files = {**config({'chargers':[{'name':'off','template':'go-e','deviceDisable':True}]}), 'db':encoded(raw)}
    result = preview_import('evcc', files, PROFILES)
    assert result['devices'] == []
    assert sum('Deaktiviertes Gerät' in w for w in result['warnings']) == 2
