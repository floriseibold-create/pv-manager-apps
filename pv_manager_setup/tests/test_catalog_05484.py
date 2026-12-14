"""Verify identity and transport selection through the installable catalog."""
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from test_service_info import server


class CatalogIdentityTests(TestCase):
    @classmethod
    def setUpClass(cls):
        payload = Path(__file__).resolve().parents[1] / "rootfs/opt/pv_manager/pv_manager_payload.zip"
        with patch.object(server, "PAYLOAD", payload):
            cls.catalog = server._profiles()

    def candidates(self, rows):
        devices, entities = [], []
        for device_id, maker, model, platform, measurement in rows:
            devices.append(dict(id=device_id, manufacturer=maker, model=model, name=device_id))
            entities.append(dict(device_id=device_id, entity_id=f"sensor.{device_id}_{measurement}", platform=platform))
        with patch.multiple(server, _profiles=lambda: self.catalog, _config_entries=lambda: [],
                            _installed_domains=lambda: set(), _registry_snapshot=lambda: (devices, entities),
                            _modbus_manager_inventory=lambda: []):
            return {(r["profile_id"], r["device"]["id"]) for r in server._scan_profiles()
                    if r["score"] >= 70 and r.get("device")}

    def test_two_chargers_and_unrelated_devices_on_same_ocpp_instance(self):
        found = self.candidates([("left","GoodWe","GW11K-HCA-G30","ocpp","power_active_import"),
                                 ("right","GoodWe","GW11K-HCA-G30","ocpp","power_active_import"),
                                 ("other","Other","GW11K-HCA-G30","ocpp","power_active_import"),
                                 ("bridge","GoodWe","GW11K-HCA-G30","mqtt","power")])
        self.assertEqual({device for profile,device in found if profile=="goodwe_hca_g3_11"}, {"left","right"})
        self.assertFalse(any(profile=="goodwe_hca_g3_22" for profile,_ in found))

    def test_shared_device_requires_battery_measurement(self):
        rows = [("ess","Midea","Hiconics HEC2","mqtt","pv_power")]
        self.assertIn(("midea_hec2","ess"), self.candidates(rows))
        self.assertNotIn(("midea_hec2_battery","ess"), self.candidates(rows))
        self.assertIn(("midea_hec2_battery","ess"), self.candidates(rows+[("ess","Midea","HEC2","mqtt","battery_soc")]))
        self.assertNotIn(("midea_hec2_battery","ess"), self.candidates([("ess","Midea","HEC2","mqtt","max_soc")]))

    def test_unknown_platform_does_not_enable_ocpp_wallbox_profile(self):
        found=self.candidates([("hub","Sungrow","AC22E-01","modbus","power"),
                               ("ac","Midea","Breezeless","mqtt","ac_power")])
        self.assertNotIn(("sungrow_ac22e_ocpp","hub"),found)
        self.assertNotIn(("midea_hec2","ac"),found)
