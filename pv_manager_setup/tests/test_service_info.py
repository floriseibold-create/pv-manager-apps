from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "pv_manager_setup" / "app"
sys.path.insert(0, str(APP))
spec = importlib.util.spec_from_file_location("pvsetup_server_service_test", APP / "server.py")
server = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = server
spec.loader.exec_module(server)


class ServiceInfoTests(unittest.TestCase):
    def setUp(self) -> None:
        self.old_storage_entries = server._storage_config_entries
        self.old_registry = server._registry_snapshot
        self.old_profiles = server._profiles
        self.old_json_load = server._json_load
        server._storage_config_entries = lambda: [{
            "entry_id": "ce-tuya",
            "domain": "tuya_local",
            "title": "Wallbox Schuppen",
            "data": {"host": "192.168.1.50", "local_key": "ABCDEF123456", "device_id": "dev1"},
            "options": {"port": 6668},
        }]
        server._registry_snapshot = lambda: ([], [{
            "entity_id": "sensor.wallbox_status",
            "device_id": "dev1",
            "unique_id": "status1",
            "platform": "tuya_local",
            "config_entry_id": "ce-tuya",
        }])
        server._profiles = lambda: [SimpleNamespace(installation={"domain": "tuya_local"})]
        server._json_load = lambda path, default=None: default

    def tearDown(self) -> None:
        server._storage_config_entries = self.old_storage_entries
        server._registry_snapshot = self.old_registry
        server._profiles = self.old_profiles
        server._json_load = self.old_json_load

    def test_masked_by_default(self):
        result = server._service_info(reveal=False)
        entry = result["integrations"][0]
        self.assertEqual(entry["data"]["host"], "192.168.1.50")
        self.assertNotEqual(entry["data"]["local_key"], "ABCDEF123456")
        self.assertIn("••••••", entry["data"]["local_key"])
        self.assertEqual(entry["addresses"][0]["value"], "ce-tuya")
        self.assertTrue(any(row["key"].endswith("local_key") for row in entry["secrets"]))

    def test_reveal_returns_secret_only_on_explicit_path(self):
        result = server._service_info(reveal=True)
        self.assertEqual(result["integrations"][0]["data"]["local_key"], "ABCDEF123456")


if __name__ == "__main__":
    unittest.main()
