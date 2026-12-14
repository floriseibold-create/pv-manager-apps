"""EOS history audit is read-only, version-tolerant, bounded and exportable."""
from __future__ import annotations

import csv
import io
import json
import os
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1] / 'app'
sys.path.insert(0, str(APP_DIR))
from eos_audit import (create_audit, extract_records, key_list, parse_time, summarize_series, eos_get_json)

NOW = datetime(2026, 10, 25, 9, 30, tzinfo=timezone.utc)


def test_series_supports_pandas_index_and_json_root():
    series = {'2026-10-24T08:00:00+02:00': 150, '2026-10-24T09:00:00+02:00': 160}
    assert extract_records(series) == (list(series.items()), True)
    assert extract_records({'root': series})[1] is True
    assert extract_records({'data': [{'datetime': '2026-10-24T08:00:00Z', 'value': 5}]})[1] is True
    assert extract_records({'foo': 1}) == ([], False)
    assert key_list({'keys': ['grid_import', 'grid_import', 'pv']}) == ['grid_import', 'pv']
    assert parse_time('not-a-time') is None


def test_summary_uses_real_window_not_a_fake_zero_and_detects_gaps():
    series = {'2026-10-01T10:00:00Z': 9999,
              '2026-10-24T05:00:00Z': 1,
              '2026-10-24T06:00:00Z': None,
              '2026-10-24T07:00:00Z': 3,
              '2026-10-24T15:00:00Z': 5}
    summary, rows = summarize_series('pv', series, 7, NOW)
    assert len(rows) == 4
    assert summary['numeric_samples'] == 3
    assert summary['invalid_or_missing_samples'] == 1
    assert summary['large_gaps'] == 1
    assert summary['maximum'] == 5


def test_unknown_format_is_not_misreported_as_empty():
    summary, rows = summarize_series('unexpected', {'metadata': 1}, 42, NOW)
    assert summary['format_recognized'] is False
    assert 'Unbekanntes' in summary['warning']
    assert not rows


def test_eos_audit_download_produces_original_values_and_omits_secrets(tmp_path):
    seen = []
    def fetch(base, url):
        seen.append(('GET', url))
        if url == '/v1/measurement/keys':
            return ['pv_power_w', 'battery_soc']
        if url == '/v1/prediction/keys':
            return {'keys': ['pvforecast_ac_power']}
        if url == '/v1/admin/database/stats':
            return {'records': 100, 'backend': 'sqlite'}
        if 'pv_power_w' in url:
            return {'2026-10-24T07:00:00+02:00': 3400, '2026-10-24T08:00:00+02:00': 3500}
        if 'battery_soc' in url:
            return {'2026-10-24T06:00:00Z': 86}
        if 'pvforecast_ac_power' in url:
            return {'2026-10-25T10:00:00Z': 2100}
        raise AssertionError(url)
    config = {'secrets': {'tesla_token': 'NEVER_EXPORT'},
              'adapter': {'homeassistant': {'grid_import_emr_entity_ids': ['sensor.import'],
                                            'secret_token': 'NEVER_EXPORT'}},
              'devices': {'batteries': {'my_battery': {'capacity_wh': 6400}},
                          'electric_vehicles': {'my_tesla': {'capacity_wh': 60000}}}}
    result = create_audit('http://eos:8503', config, tmp_path, now=NOW, days=42,
                          fetch=fetch, adapter_fields=('grid_import_emr_entity_ids',))
    assert result['measurements_found'] == 2
    assert result['prediction_keys_found'] == 1
    assert all(m == 'GET' for m, _ in seen)
    archive = tmp_path / result['archive']
    assert archive.stat().st_size > 0
    assert oct(archive.stat().st_mode & 0o777) == '0o600'
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        assert 'audit_manifest.json' in names
        assert 'overview.csv' in names
        assert len([x for x in names if x.startswith('measurement/')]) == 2
        manifest_text = z.read('audit_manifest.json').decode()
        assert 'NEVER_EXPORT' not in manifest_text
        manifest = json.loads(manifest_text)
        assert manifest['homeassistant_bindings']['grid_import_emr_entity_ids'] == ['sensor.import']
        assert manifest['device_ids']['batteries'] == ['my_battery']
        pv_csv = z.read(next(x for x in names if 'pv_power_w' in x)).decode('utf-8-sig')
        assert '3400' in pv_csv and '3500' in pv_csv


def test_one_missing_eos_series_does_not_destroy_good_export(tmp_path):
    def fetch(base, path):
        if path.endswith('/keys'):
            return ['good', 'bad'] if '/measurement/' in path else []
        if path.endswith('/stats'):
            raise RuntimeError('endpoint not enabled')
        if 'bad' in path:
            raise RuntimeError('HTTP 404')
        return {'2026-10-25T08:00:00Z': 1}
    result = create_audit('http://eos:8503', {}, tmp_path, days=7, now=NOW, fetch=fetch)
    assert result['database_stats_available'] is False
    assert len(result['measurements']) == 2
    assert any(x.get('error') for x in result['measurements'])
    assert (tmp_path / result['archive']).is_file()


def test_audit_refuses_other_periods_and_unsafe_path(tmp_path):
    try:
        create_audit('http://eos:8503', {}, tmp_path, days=365)
        assert False, 'expected error'
    except ValueError:
        pass
    try:
        eos_get_json('http://eos:8503', 'http://example.com/v1/health')
        assert False, 'expected error'
    except ValueError:
        pass
