"""Regression tests for guided selection from a Modbus Manager inventory."""
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from test_service_info import server


class RegistryIdentityTests(TestCase):
    def setUp(self):
        payload = Path(__file__).resolve().parents[1] / "rootfs/opt/pv_manager/pv_manager_payload.zip"
        with patch.object(server, "PAYLOAD", payload):
            self.profile = next(item for item in server._profiles() if item.profile_id == "sungrow_sh")
        self.template = self.profile.backend["templateKey"]
        self.logical = {"template_key": self.template, "prefix": "wr", "slave_id": 1}
        self.hubs = [
            {"entry_id": hub, "title": hub, "host": host, "port": 502, "devices": [self.logical]}
            for hub, host in [("hub_a", "192.0.2.12"), ("hub_b", "192.0.2.18")]
        ]
        self.devices = [
            {"id": hub["entry_id"] + "_device", "name": "Sungrow", "config_entries": [hub["entry_id"]],
             "identifiers": [["modbus_manager", f"modbus_manager_{hub['host']}_502_wr_1_{self.template}"]]}
            for hub in self.hubs
        ]

    def scan(self):
        with patch.multiple(server, _profiles=lambda: [self.profile],
                            _config_entries=lambda: [], _installed_domains=lambda: {"modbus_manager"},
                            _registry_snapshot=lambda: (self.devices, []), _modbus_manager_inventory=lambda: self.hubs):
            return server._scan_profiles()

    def test_two_hubs_with_identical_templates_preserve_both_device_ids(self):
        rows = self.scan()
        self.assertEqual({(r["device"]["id"], r["device"]["config_entry_id"], r["modbus_endpoint"]["host"]) for r in rows},
                         {("hub_a_device", "hub_a", "192.0.2.12"), ("hub_b_device", "hub_b", "192.0.2.18")})
        self.assertTrue(all(not r["requires_registry_device"] for r in rows))

    def test_unowned_or_ambiguous_identifier_never_selects_another_device(self):
        other_entry = {**self.devices[0], "config_entries": ["hub_b"], "id": "another_device"}
        self.devices[:] = [other_entry, self.devices[1]]
        blocked = next(r for r in self.scan() if r["device"]["config_entry_id"] == "hub_a")
        self.assertTrue(blocked["requires_registry_device"])
        self.devices.extend([{**other_entry, "config_entries": ["hub_a"], "id": x} for x in ("duplicate_1", "duplicate_2")])
        self.assertIsNone(server._mm_registry_device(self.hubs[0], self.logical, self.devices))

    def test_ip_change_uses_the_stable_logical_id_only_within_its_own_hub(self):
        self.hubs[0]["host"] = "192.0.2.100"
        match = server._mm_registry_device(self.hubs[0], self.logical, self.devices)
        self.assertEqual(match["id"], "hub_a_device")
        self.devices.append({**self.devices[0], "id": "stale_registry_entry"})
        self.assertIsNone(server._mm_registry_device(self.hubs[0], self.logical, self.devices))

    def test_legacy_slave_id_requires_unique_unit_on_its_hub(self):
        self.devices[0]["identifiers"] = [["modbus_manager", "modbus_manager_192.0.2.12_502_slave_1"]]
        self.assertEqual(server._mm_registry_device(self.hubs[0], self.logical, self.devices)["id"], "hub_a_device")
        self.hubs[0]["devices"].append({"template_key": "another_template", "slave_id": 1})
        self.assertIsNone(server._mm_registry_device(self.hubs[0], self.logical, self.devices))

    def test_draft_repair_requires_one_matching_logical_device(self):
        row = {"profile": self.profile.profile_id,
               "ha": {"device_id": "mm:hub_a:" + self.template + ":1"}}
        results = self.scan()
        with patch.object(server, "_scan_profiles", return_value=results + [results[0]]):
            server._repair_mm_rows([row])
            self.assertTrue(row["ha"]["device_id"].startswith("mm:"))
        with patch.object(server, "_scan_profiles", return_value=results):
            server._repair_mm_rows([row])
        self.assertEqual(row["ha"], {"device_id": "hub_a_device", "config_entry_id": "hub_a"})

    def test_explicit_empty_vehicle_list_and_legacy_vehicle_profile(self):
        entry = {"domain": "pv_manager", "entry_id": "pv", "data": {"vehicle_profile": "wallbox_only", "vehicles": []}}
        with patch.multiple(server, _config_entries=lambda: [entry], _profiles=lambda: [], _registry_snapshot=lambda: ([], [])):
            self.assertEqual(server._configured_pv_manager_model()["vehicles"], [])
            del entry["data"]["vehicles"]
            self.assertEqual(server._configured_pv_manager_model()["vehicles"][0]["profile"], "wallbox_only")
