"""Phase 2 owner-dashboard update without HA runtime installation."""
from __future__ import annotations
import ast
from pathlib import Path

MODULE=Path(__file__).resolve().parents[2]/'custom_components'/'pv_manager'/'dashboard.py'


def _repair():
    code=MODULE.read_text(encoding='utf-8')
    node=next(node for node in ast.parse(code).body if isinstance(node,ast.FunctionDef) and node.name=='_repair_powercharge_controls')
    namespace={'Any':object}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(MODULE),'exec'),namespace)
    return namespace['_repair_powercharge_controls']


def test_existing_dashboard_gets_limit_bindings_without_rebuilding():
    repair=_repair()
    card={'type':'custom:pv-manager-wallbox-sessions-card','wallboxes':[{'id':'wallbox1','vehicles':[{'id':'bk123','name':'Tesla'}]}], 'custom_user_label':'Leave as is'}
    dashboard={'views':[{'cards':[{'type':'custom:pv-manager-collapse-card-v2','card':card}]}],'user_customizations':{'keep':True}}
    ids={'vehicle_normal_limit_bk123':'number.pv_manager_bk123_alltags_ladelimit','setting_vehicle_bk123_pv_surplus_max_soc':'number.pv_manager_bk123_pv_max','powercharge':'switch.powercharge','powercharge_target_power':'number.powercharge_target'}
    assert repair(dashboard,ids)
    assert card['wallboxes'][0]['vehicles'][0]['normal_limit']==ids['vehicle_normal_limit_bk123']
    assert card['wallboxes'][0]['vehicles'][0]['pv_max_soc']==ids['setting_vehicle_bk123_pv_surplus_max_soc']
    assert dashboard['user_customizations']=={'keep':True}
    assert card['custom_user_label']=='Leave as is'
    assert not repair(dashboard,ids)


def test_unknown_missing_device_bindings_do_not_create_bogus_entities():
    repair=_repair()
    card={'type':'custom:pv-manager-wallbox-sessions-card','wallboxes':[{'vehicles':[{'id':'missing'}]}]}
    assert not repair(card,{})
    assert 'normal_limit' not in card['wallboxes'][0]['vehicles'][0]
    assert 'pv_max_soc' not in card['wallboxes'][0]['vehicles'][0]


def test_generated_dashboard_includes_both_current_limit_sources():
    source=MODULE.read_text(encoding='utf8')
    assert '"normal_limit": entity(f"vehicle_normal_limit_{vehicle_id}")' in source
    assert '"pv_max_soc": entity(f"setting_vehicle_{vehicle_id}_pv_surplus_max_soc")' in source
