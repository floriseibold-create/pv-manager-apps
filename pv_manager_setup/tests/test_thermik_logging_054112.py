"""Setup Assistant's independent long-term archive options and exports."""
import csv, gzip, io, json, sys, zipfile
from pathlib import Path
APP=Path(__file__).resolve().parents[1]/'app'
sys.path.insert(0,str(APP))
import server

def test_thermal_settings_preserve_decision_log_and_export(tmp_path,monkeypatch):
    monkeypatch.setattr(server,'DECISION_LOG_CONFIG',tmp_path/'logging.json')
    monkeypatch.setattr(server,'THERMAL_LOG_DIR',tmp_path/'thermal')
    cfg=server._save_decision_log_config({'retention_days':7,'max_mb':25,'thermal_months':48,'thermal_max_mb':200,'thermal_enabled':False})
    assert cfg['retention_days']==7 and cfg['max_mb']==25
    assert cfg['thermal_months']==48 and cfg['thermal_max_mb']==200 and not cfg['thermal_enabled']
    cfg=server._save_decision_log_config({'thermal_months':3,'thermal_max_mb':12})
    assert cfg['thermal_months']==24 and cfg['thermal_max_mb']==50 and cfg['retention_days']==7
    path=server.THERMAL_LOG_DIR/'entry'/'thermal-2026-12-0000.jsonl.gz';path.parent.mkdir(parents=True)
    row={'timestamp':'2026-12-06T10:53:36+00:00','vehicle_id':'car','data':{'energy_added_kwh':{'value':1.5}},'wallbox_before':{'integrated_kwh':1.4,'counter_raw':14,'raw_metrics':{'e':14,'p':102}},'wallbox_after':{'integrated_kwh':1.6,'counter_raw':16},'wallbox_preferred_source':'native_counter'}
    with gzip.open(path,'wt') as f:f.write(json.dumps(row)+'\n')
    assert server._thermal_stats()['records']==1
    with zipfile.ZipFile(io.BytesIO(server._thermal_archive('zip'))) as z:assert z.namelist()==['thermal_logs/entry/'+path.name]
    result=list(csv.DictReader(io.StringIO(server._thermal_archive('csv').decode('utf-8-sig'))))
    assert result[0]['vehicle_id']=='car' and result[0]['energy_added_kwh.value']=='1.5' and result[0]['wallbox_after.integrated_kwh']=='1.6'

    assert result[0]['wallbox_before.counter_raw']=='14' and json.loads(result[0]['wallbox_before.raw_metrics'])=={'e':14,'p':102}
    assert result[0]['wallbox_preferred_source']=='native_counter'
