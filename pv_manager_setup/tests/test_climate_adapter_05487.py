"""Exercise the shipped profile catalog, electrical evidence and EOS request formatter."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import test_catalog_05484 as catalog
from test_service_info import server

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "custom_components" / "pv_manager"))
from climate_power import ClimatePowerAdapter
from strategic_planner import make_request


class ClimateContract(TestCase):
    def setUp(self):
        self.now = datetime(2026, 11, 25, 18, tzinfo=timezone.utc)
        self.states = {}
        self.mapping = {}
        self.adapter = ClimatePowerAdapter()

    def set_sensor(self, role, value, unit):
        entity = "sensor." + role
        self.mapping["heat_pump_" + role] = entity
        self.states[entity] = SimpleNamespace(state=value, attributes={"unit_of_measurement": unit},
                                              last_updated=self.now, last_reported=self.now)

    def read(self, heat=False):
        return self.adapter.read(self.mapping, self.states.get, self.now, 45, heat)

    def test_missing_zero_and_stale(self):
        self.assertIsNone(self.read().watts)
        self.set_sensor("power", "0", "kW")
        self.assertEqual(self.read().watts, 0)
        self.now += timedelta(minutes=5)
        self.assertIsNone(self.read().watts)
        self.set_sensor("power", "0.81", "kW")
        self.assertEqual(self.read().watts, 810)
        self.set_sensor("power", "unavailable", "W")
        self.assertIsNone(self.read().watts)

    def test_counted_energy_and_reset(self):
        self.set_sensor("electrical_energy", 1, "kWh")
        self.assertIsNone(self.read().watts)
        self.now += timedelta(minutes=10)
        self.set_sensor("electrical_energy", 1.1, "kWh")
        self.assertAlmostEqual(self.read().watts, 600)
        self.assertEqual(self.read().interval_s, 600)
        self.now += timedelta(minutes=11)
        self.assertIsNone(self.read().watts)
        self.set_sensor("electrical_energy", 0, "kWh")
        self.assertIsNone(self.read().watts)

    def test_alternate_sources(self):
        self.set_sensor("thermal_power", 2.4, "kW")
        self.set_sensor("operating_cop", 3, None)
        self.assertEqual(self.read(True).watts, 800)
        self.assertIsNone(self.read(False).watts)
        for key, value, unit in [('current', 4, 'A'), ('voltage', 230, 'V'), ('power_factor', 90, '%')]:
            self.set_sensor("single_phase_" + key, value, unit)
        self.assertEqual(self.read().watts, 828)

    def test_model_identity(self):
        catalog.CatalogIdentityTests.setUpClass()
        pairs = [('bosch_climate','Bosch','CL7000i 35 ES'),('buderus_logacool','Buderus','Logacool AC166i'),
                 ('haier_pearl','Haier','Pearl Premium'),('vaillant_climavair','Vaillant','climaVAIR plus')]
        profiles = [p for p in catalog.CatalogIdentityTests.catalog if p.profile_id in {r[0] for r in pairs}]
        devices = [dict(id=i, manufacturer=m, model=n) for i,m,n in pairs]
        devices.append(dict(id='other', manufacturer='Bosch', model='Compress 7000'))
        entities = [dict(device_id=d['id'], entity_id='climate.'+d['id'], platform='modbus') for d in devices]
        with patch.multiple(server, _profiles=lambda: profiles, _config_entries=lambda: [],
                            _installed_domains=lambda: set(), _registry_snapshot=lambda: (devices, entities),
                            _modbus_manager_inventory=lambda: []):
            found = {(r['profile_id'],r['device']['id']) for r in server._scan_profiles() if r.get('device')}
        self.assertEqual(found, {(i,i) for i,_,_ in pairs})

    def test_heating_plan_with_unknown_electricity_and_cooling_exclusion(self):
        forecast = dict(issued_at=self.now.isoformat(), start=self.now.isoformat(), pv_w=[2000]*24, load_w=[500]*24,
                        buy_eur_kwh=[.3]*24, sell_eur_kwh=[.08]*24)
        zone = dict(id="room", kind="thermal", value=21, minimum=19, maximum=23, target=21,
                    power_w=1000, fresh=True, available=True, optional_wh=450,
                    climate_telemetry=dict(**self.read().export(), hvac_mode="heat"))
        wire = make_request(self.now, forecast, [zone], {"coherent":True}).wire()
        self.assertEqual(wire['parameters']['dishwasher']['device_id'], 'room')
        self.assertIsNone(wire['devices']['room']['climate_telemetry']['power_w'])
        zone['climate_telemetry']['hvac_mode'] = "cool"
        with self.assertRaisesRegex(ValueError, "unavailable"):
            make_request(self.now, forecast, [zone], {"coherent":True})
