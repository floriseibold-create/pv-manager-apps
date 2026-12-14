"""Release 0.5.4.50: manual 72h Solcast response and native HA types."""
from __future__ import annotations
from datetime import datetime, timedelta
from pathlib import Path
from types import MappingProxyType
import importlib.util
from zoneinfo import ZoneInfo
import pytest

ROOT = Path(__file__).resolve().parents[2]
path = ROOT / "custom_components/pv_manager/eos_forecast.py"
spec = importlib.util.spec_from_file_location("forecast_05450", path)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)

BERLIN = ZoneInfo("Europe/Berlin")

def manual_response(*, native=False, tuple_rows=False, nested=False):
    start = datetime(2026, 11, 1, 16, 0, tzinfo=BERLIN)
    rows = []
    for i in range(144):
        local_time = start + timedelta(minutes=i * 30)
        # Real first two user-provided values, plus valid night-time zeroes.
        power = 0.2 if i == 0 else 0.0452 if i == 1 else 0.0 if 2 <= i < 30 else 1.2
        item = MappingProxyType({
            "period_start": local_time if native else local_time.isoformat(),
            "pv_estimate": power,
            "pv_estimate10": 0.0,
            "pv_estimate90": power,
        })
        rows.append(item)
    content = tuple(rows) if tuple_rows else rows
    return {"response": {"data": content}} if nested else {"data": content}

@pytest.mark.parametrize("native", [False, True])
@pytest.mark.parametrize("tuple_rows", [False, True])
@pytest.mark.parametrize("nested", [False, True])
def test_complete_72h_response_is_parsed(native, tuple_rows, nested):
    response = manual_response(native=native, tuple_rows=tuple_rows, nested=nested)
    payload, stats = mod.build_eos_pvforecast_import(response)
    assert stats["rows"] == 144
    assert stats["interval_seconds"] == 1800
    assert payload["pvforecast_ac_power"][:3] == [200.0, 45.2, 0.0]
    mod.validate_forecast_window(
        payload, datetime(2026, 11, 1, 16, 50, tzinfo=BERLIN), hours=24
    )

def test_empty_response_exposes_shape_not_fake_weather_failure():
    with pytest.raises(ValueError, match="data_anzahl=0") as err:
        mod.build_eos_pvforecast_import({"data": []})
    assert "keys=[data]" in str(err.value)

def test_native_datetime_and_zero_not_dropped():
    points = mod.extract_solcast_points(manual_response(native=True, tuple_rows=True))
    assert len(points) == 144 and points[2][1] == 0.0

def test_nonfinite_values_rejected():
    assert mod.extract_solcast_points({"data": [
        {"period_start": datetime(2026, 11, 1, 16, tzinfo=BERLIN), "pv_estimate": "nan"},
        {"period_start": datetime(2026, 11, 1, 16, 30, tzinfo=BERLIN), "pv_estimate": "inf"},
    ]}) == []
