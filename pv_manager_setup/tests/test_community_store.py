from unittest import TestCase
from unittest.mock import Mock, patch

from test_service_info import server
from community_store import StoreCommandError, prepare_repository

URL = "https://github.com/Example/Wallbox"
ROW = {"id": 128, "category": "integration", "domain": "wallbox", "full_name": "example/wallbox"}


class CommunityStoreTests(TestCase):
    def test_known_default_repository_goes_directly_to_install(self):
        command = Mock(side_effect=[[ROW], None])
        result = prepare_repository(URL, "wallbox", "", command)
        self.assertTrue(result["restart_required"])
        self.assertEqual(command.call_args.args[0], {"type": "marketplace/repository/install", "repository": "128"})

    def test_missing_repo_requires_exact_catalog_and_repo_consent(self):
        for approval in ["", "true", "marketplace:other/wallbox", "hacs:example/wallbox"]:
            command = Mock(return_value=[])
            answer = prepare_repository(URL, "wallbox", approval, command)
            self.assertEqual(answer["action"], "confirm_repository")
            self.assertEqual(answer["repository"], URL)
            self.assertEqual(command.call_count, 1)

    def test_legacy_add_confirmed_by_list_before_download(self):
        command = Mock(side_effect=[StoreCommandError("unknown_command","unknown"), [], {}, [ROW], {}])
        prepare_repository(URL, "wallbox", "hacs:example/wallbox", command)
        calls = [c.args[0] for c in command.call_args_list]
        self.assertEqual(calls[2], {"type": "hacs/repositories/add", "category":"integration", "repository":URL})
        self.assertEqual(calls[-1], {"type": "hacs/repository/download", "repository":"128"})

    def test_empty_ack_does_not_imply_registration(self):
        command = Mock(side_effect=[[], {}, []])
        with self.assertRaisesRegex(RuntimeError, "nicht bestätigt"):
            prepare_repository(URL, "wallbox", "marketplace:example/wallbox", command)
        self.assertEqual(command.call_count, 3)

    def test_denied_catalog_access_never_falls_back(self):
        with patch.object(server, "_component_files_present", return_value=False), patch.object(
            server, "_ha_ws_result", side_effect=StoreCommandError("unauthorized","denied")
        ), patch.object(server, "_install_custom_component") as direct:
            with self.assertRaisesRegex(RuntimeError, "Administrator"):
                server._prepare_custom_dependency(URL, "wallbox")
            direct.assert_not_called()

    def test_files_must_exist_before_suggesting_restart(self):
        with patch.object(server, "_component_files_present", return_value=False), patch.object(
            server, "_ha_ws_result", side_effect=[[ROW], None]
        ):
            with self.assertRaisesRegex(RuntimeError, "Dateien"):
                server._prepare_custom_dependency(URL, "wallbox")

    def test_already_installed_concurrent_add_and_invalid_reply(self):
        command=Mock(return_value=[{**ROW, "installed": True}])
        prepare_repository(URL,"wallbox","marketplace:example/wallbox",command)
        self.assertEqual(command.call_count,1)
        command=Mock(side_effect=[[], StoreCommandError("exists","exists"), [ROW], [ROW], None])
        self.assertTrue(prepare_repository(URL,"wallbox","marketplace:example/wallbox",command)["restart_required"])
        for response in ({}, [dict(ROW, category="theme")], [dict(ROW, domain="other")]):
            with self.assertRaises(RuntimeError):
                prepare_repository(URL,"wallbox","",Mock(return_value=response))
