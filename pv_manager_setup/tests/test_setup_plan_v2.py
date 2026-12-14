from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "pv_manager_setup" / "app"
sys.path.insert(0, str(APP))
spec = importlib.util.spec_from_file_location("pvsetup_server_test", APP / "server.py")
server = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = server
spec.loader.exec_module(server)


def profile(profile_id: str, name: str):
    return SimpleNamespace(profile_id=profile_id, display_name=name, kind=name.lower())


class SetupPlanV2Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.old_profiles = server._profiles
        self.old_configured = server._configured_pv_manager_model
        server._profiles = lambda: [
            profile("inv", "Inverter"),
            profile("bat", "Battery"),
            profile("wb", "Wallbox"),
            profile("car", "Vehicle"),
        ]
        server._configured_pv_manager_model = lambda: {
            "version": 2,
            "base": {"entry_id": "entry1", "entry_version": 7, "fingerprint": "same"},
            "inverters": [{
                "id": "inv1", "profile": "inv", "name": "WR",
                "mappings": {"pv_power": "sensor.pv"},
                "ha": {"device_id": "dev_inv", "config_entry_id": "ce_inv"},
            }],
            "batteries": [], "wallboxes": [], "heat_pumps": [], "vehicles": [],
        }

    def tearDown(self) -> None:
        server._profiles = self.old_profiles
        server._configured_pv_manager_model = self.old_configured

    def test_existing_identity_and_mapping_survive_round_trip(self):
        payload = {
            "version": 2,
            "base": {"entry_id": "entry1", "entry_version": 7, "fingerprint": "same"},
            "installation_name": "House",
            "forecast_profile": "none",
            "inverters": [{"id": "inv1", "profile": "inv", "name": "Renamed WR"}],
            "batteries": [], "wallboxes": [], "heat_pumps": [], "vehicles": [],
            "removed_device_ids": [],
            "_selection_meta": {"row_count": 1, "selected_count": 1},
        }
        clean = server._clean_setup_payload(payload, for_plan=True)
        dev = clean["inverters"][0]
        self.assertEqual(dev["id"], "inv1")
        self.assertEqual(dev["name"], "Renamed WR")
        self.assertEqual(dev["mappings"], {"pv_power": "sensor.pv"})
        self.assertEqual(dev["ha"]["device_id"], "dev_inv")

    def test_single_wallbox_is_safe_default_link_for_new_vehicle(self):
        payload = {
            "version": 2, "base": {}, "installation_name": "House", "forecast_profile": "none",
            "inverters": [], "batteries": [],
            "wallboxes": [{"id": "wb1", "profile": "wb", "name": "WB"}],
            "heat_pumps": [],
            "vehicles": [{"id": "car1", "profile": "car", "name": "Car"}],
            "_selection_meta": {"row_count": 2, "selected_count": 2},
        }
        # no configured installation for this case
        server._configured_pv_manager_model = lambda: {}
        clean = server._clean_setup_payload(payload, for_plan=False)
        self.assertEqual(clean["vehicles"][0]["wallbox_id"], "wb1")

    def test_multiple_wallboxes_never_link_by_list_position(self):
        payload = {
            "version": 2, "base": {}, "installation_name": "House", "forecast_profile": "none",
            "inverters": [], "batteries": [],
            "wallboxes": [
                {"id": "wb1", "profile": "wb", "name": "WB1"},
                {"id": "wb2", "profile": "wb", "name": "WB2"},
            ],
            "heat_pumps": [],
            "vehicles": [{"id": "car1", "profile": "car", "name": "Car"}],
            "_selection_meta": {"row_count": 3, "selected_count": 3},
        }
        server._configured_pv_manager_model = lambda: {}
        clean = server._clean_setup_payload(payload, for_plan=False)
        self.assertNotIn("wallbox_id", clean["vehicles"][0])

    def test_replacement_keeps_wallbox_slot_and_phase_settings(self):
        configured = server._configured_pv_manager_model()
        configured["wallboxes"] = [{"id": "wallbox_1", "profile": "wb", "phase_switch_enabled": True,
                                    "mappings": {"wallbox_current": "number.old"}, "ha": {"device_id": "old"}}]
        server._configured_pv_manager_model = lambda: configured
        payload = {"base": configured["base"], "removed_device_ids": ["wallbox_1"],
                   "wallboxes": [{"id": "new", "profile": "wb", "ha": {"device_id": "new-ha"}}],
                   "vehicles": [{"id": "car", "profile": "car", "wallbox_id": "wallbox_1"}]}
        result = server._clean_setup_payload(payload, for_plan=True)
        box = result["wallboxes"][0]
        self.assertEqual(box["id"], "wallbox_1")
        self.assertEqual(box["ha"]["device_id"], "new-ha")
        self.assertEqual(box["mappings"], {})
        self.assertTrue(box["phase_switch_enabled"])
        self.assertEqual(result["vehicles"][0]["wallbox_id"], "wallbox_1")
        self.assertEqual(result["removed_device_ids"], [])

    def test_resume_offer_requires_plan_to_match_latest_draft(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.multiple(server, PENDING_PLAN=root / "plan", DRAFT_FILE=root / "draft",
                                STATE_FILE=root / "state", _configured_pv_manager_model=lambda: {}):
                self.assertEqual(server._installation_model()["source"], "empty")
                saved = server._save_plan_and_draft({
                    "installation_name": "Anlage",
                    "inverters": [{"profile": "inv", "name": "WR"}],
                    "batteries": [{"profile": "bat"}],
                })
                resumed = server._installation_model()
                self.assertTrue(resumed["plan_ready"])
                self.assertEqual(saved["inverters"][0]["id"], resumed["active"]["inverters"][0]["id"])
                saved["inverters"][0]["name"] = "Neuer Entwurf"
                server._write_draft(saved)
                resumed = server._installation_model()
                self.assertFalse(resumed["plan_ready"])
                self.assertEqual(resumed["active"]["inverters"][0]["name"], "Neuer Entwurf")

    def test_forecast_only_draft_can_supersede_first_setup_plan(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.multiple(server, PENDING_PLAN=root / "plan", DRAFT_FILE=root / "draft",
                                STATE_FILE=root / "state", _configured_pv_manager_model=lambda: {}):
                server._save_plan_and_draft({
                    "installation_name": "Erster Name", "inverters": [{"profile": "inv"}],
                    "batteries": [{"profile": "bat"}],
                })
                server._write_draft({"installation_name": "Zweiter Name"})
                current = server._installation_model()
                self.assertFalse(current["plan_ready"])
                self.assertEqual(current["active"]["installation_name"], "Zweiter Name")

    def test_partial_first_draft_survives_a_rejected_handoff(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.multiple(server, PENDING_PLAN=root / "plan", DRAFT_FILE=root / "draft",
                                STATE_FILE=root / "state", _configured_pv_manager_model=lambda: {}):
                good = server._save_plan_and_draft({"inverters": [{"profile": "inv"}], "batteries": [{"profile": "bat"}]})
                partial = server._write_draft({**good, "batteries": []})
                with self.assertRaisesRegex(RuntimeError, "Speicher"):
                    server._save_plan_and_draft(partial)
                self.assertEqual(server._json_load(server.PENDING_PLAN, {}), good)
                self.assertEqual(server._installation_model()["active"]["inverters"][0]["id"], good["inverters"][0]["id"])
                server._atomic_json_write(server.PENDING_PLAN, partial)  # Plan from version 0.5.4.82
                self.assertFalse(server._installation_model()["plan_ready"])

    def test_wrong_kind_cannot_satisfy_first_installation(self):
        server._configured_pv_manager_model = lambda: {}
        with self.assertRaisesRegex(RuntimeError, "Geräteauswahl prüfen"):
            server._clean_setup_payload({"inverters": ["inv"], "batteries": ["inv"]}, for_plan=True)

    def test_optimistic_lock_rejects_changed_configuration(self):
        payload = {
            "version": 2,
            "base": {"entry_id": "entry1", "entry_version": 7, "fingerprint": "old"},
            "installation_name": "House", "forecast_profile": "none",
            "inverters": [], "batteries": [], "wallboxes": [], "heat_pumps": [], "vehicles": [],
            "_selection_meta": {"row_count": 0, "selected_count": 0},
        }
        with self.assertRaisesRegex(RuntimeError, "während der Bearbeitung geändert"):
            server._clean_setup_payload(payload, for_plan=True)


if __name__ == "__main__":
    unittest.main()
