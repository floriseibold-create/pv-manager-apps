"""Phase 3: non-destructive, native HA editable workspace (no HA runtime needed)."""
from __future__ import annotations

import ast
import asyncio
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

DASHBOARD = Path(__file__).resolve().parents[2] / 'custom_components' / 'pv_manager' / 'dashboard.py'
FRONTEND = DASHBOARD.parent / 'frontend' / 'pv-manager-cards.js'


def _load_functions(*names: str):
    src = ast.parse(DASHBOARD.read_text(encoding='utf8'))
    found = [x for x in src.body if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) and x.name in names]
    assert len(found) == len(names), names
    scope = {'Any': object, '_WORKSPACE_PATH': 'mein-dashboard'}
    exec(compile(ast.fix_missing_locations(ast.Module(body=found, type_ignores=[])), str(DASHBOARD), 'exec'), scope)
    return scope


def test_workspace_is_empty_sections_view_second_tab_and_idempotent():
    f = _load_functions('_new_workspace_view', '_workspace_view', '_ensure_workspace_view')
    current = {'views':[{'path':'start','cards':[{'type':'markdown','content':'owner home'}]},
                        {'path':'ev','cards':[{'type':'tile','entity':'sensor.ev'}]}],
               'custom_user_fields': {'keep':'yes'}}
    before = deepcopy(current)
    assert f['_ensure_workspace_view'](current) is True
    own = current['views'][1]
    assert own['path'] == 'mein-dashboard'
    assert own['type'] == 'sections'
    assert own['sections'] == [{'type':'grid', 'cards':[]}]
    assert own['max_columns'] == 4
    assert current['views'][0] == before['views'][0]
    assert current['views'][2] == before['views'][1]
    assert current['custom_user_fields'] == before['custom_user_fields']
    assert f['_ensure_workspace_view'](current) is False
    assert sum(v.get('path') == 'mein-dashboard' for v in current['views']) == 1


def test_workspace_customization_survives_forced_regeneration():
    f = _load_functions('_new_workspace_view', '_workspace_view', '_ensure_workspace_view', '_preserve_workspace_view')
    current = {'views':[{'path':'start'}, f['_new_workspace_view'](), {'path':'ev'}]}
    custom = current['views'][1]
    custom['title'] = 'Meine Hauszentrale'
    custom['max_columns'] = 3
    custom['dense_section_placement'] = True
    custom['sections'] = [
       {'type':'grid','cards':[{'type':'tile', 'entity':'sensor.house_temperature','grid_options':{'columns':6, 'rows':2}}]},
       {'type':'grid','cards':[{'type':'custom:pv-manager-battery-card', 'battery':'sensor.batt'}]},
    ]
    expected = deepcopy(custom)
    fresh = {'views':[{'path':'start', 'new_version': True}, f['_new_workspace_view'](), {'path':'ev'}]}
    f['_preserve_workspace_view'](current, fresh)
    assert fresh['views'][1] == expected
    assert fresh['views'][0]['new_version'] is True
    assert fresh['views'][2]['path'] == 'ev'
    assert len(fresh['views']) == 3


def test_workspace_manual_other_view_also_preserved_and_invalid_noop():
    f = _load_functions('_new_workspace_view', '_workspace_view', '_ensure_workspace_view', '_preserve_workspace_view')
    hand = {'path':'mein-dashboard', 'type':'masonry','cards':[{'type':'markdown','content':'hello'}]}
    current = {'views':[hand]}
    fresh = {'views':[{'path':'start'}, {'path':'ev'}]}
    f['_preserve_workspace_view'](current, fresh)
    assert fresh['views'][1] == hand
    assert not f['_ensure_workspace_view'](current)
    assert not f['_ensure_workspace_view']({'views':None})
    assert f['_workspace_view'](None) is None


def test_upgrader_existing_owned_dashboard_saves_once_and_doesnt_rebuild():
    scope = _load_functions('_new_workspace_view', '_workspace_view', '_ensure_workspace_view',
                            '_preserve_workspace_view', 'async_ensure_dashboard')
    scope.update({
        'asyncio': asyncio,
        'CONF_DASHBOARD_URL_PATH': 'dashboard_url_path',
        '_DASHBOARD_MARKER': 'pv_manager_generated',
        '_options': lambda entry: {},
        '_safe_url_path': lambda value: 'pv-manager',
        '_entity_map': lambda hass,entry: {k:'sensor.'+k for k in ('enabled','strategy','day_class','pv_power_total','grid_power_total', 'battery_relative_soc','last_action','powercharge_target_power','powercharge')},
        '_repair_powercharge_controls': lambda current,entity_map:False,
    })
    async def support(_h): return {'mushroom':False, 'apexcharts':False}
    scope['_detect_custom_cards'] = support
    initial = {'pv_manager_generated':{'entry_id':'ABC'}, 'views':[{'path':'start','cards':[{'type':'markdown','content':'user edited'}]}]}
    class Storage:
        def __init__(self): self.saved=[];self.current=deepcopy(initial)
        async def async_load(self,force):return deepcopy(self.current)
        async def async_save(self,config):
            self.saved.append(deepcopy(config)); self.current=deepcopy(config)
    storage=Storage()
    async def get_storage(_h,_path): return storage,False
    scope['_dashboard_storage']=get_storage
    scope['_build_dashboard_config']=lambda h,e,c:{'views':[{'path':'start','cards':[{'type':'markdown','content':'regenerated'}]},scope['_new_workspace_view']()]}
    entry=SimpleNamespace(entry_id='ABC')
    upgrader=scope['async_ensure_dashboard']
    first=asyncio.run(upgrader(object(),entry))
    assert first['updated'] and first['reason']=='workspace_added'
    assert len(storage.saved)==1
    assert storage.current['views'][0]['cards'][0]['content']=='user edited'
    assert storage.current['views'][1]['sections']==[{'type':'grid','cards':[]}]
    second=asyncio.run(upgrader(object(),entry))
    assert not second['updated']
    assert len(storage.saved)==1
    storage.current['views'][1]['sections'].append({'type':'grid', 'cards':[{'type':'tile','entity':'sensor.myself'}]})
    force=asyncio.run(upgrader(object(),entry,force=True))
    assert force['updated']
    assert len(storage.saved)==2
    assert storage.current['views'][0]['cards'][0]['content']=='regenerated'
    assert storage.current['views'][1]['sections'][-1]['cards'][0]['entity']=='sensor.myself'


def test_frontend_cards_advertise_sections_grid_sizing():
    src=FRONTEND.read_text(encoding='utf8')
    assert "getGridOptions(){return {columns:12,rows:'auto',min_columns:6};}" in src
