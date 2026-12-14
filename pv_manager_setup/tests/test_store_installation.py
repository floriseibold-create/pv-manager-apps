"""Store lifecycle with a real release payload and isolated HA directories."""
import hashlib
import json
from pathlib import Path
import shutil
import pytest
from test_service_info import server

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def plant(tmp_path, monkeypatch):
    cfg = tmp_path / "homeassistant"
    cfg.mkdir()
    target = cfg / "custom_components/pv_manager"
    state = cfg / "pv_manager_setup"
    source = ROOT / "pv_manager_setup/rootfs/opt/pv_manager/pv_manager_payload.zip"
    payload = tmp_path / source.name
    shutil.copyfile(source, payload)
    shutil.copyfile(source.with_suffix(".sha256"), payload.with_suffix(".sha256"))
    for name, value in {"CONFIG_DIR": cfg, "PAYLOAD": payload, "STATE_DIR": state,
                        "PUBLIC_FRONTEND_BUNDLE": cfg / "www/pv_manager/cards.js"}.items():
        monkeypatch.setattr(server, name, value)
    return cfg, target


@pytest.mark.parametrize("old", [None, "0.5.4.116", "0.5.5.0"])
@pytest.mark.parametrize("eos", [False, True])
def test_install_and_repeat_with_existing_data(plant, old, eos):
    cfg, target = plant
    storage = cfg / ".storage"
    storage.mkdir()
    for name in ("core.config_entries", "lovelace.pv-manager", "pv_manager.learning"):
        (storage / name).write_bytes(b"fixture")
    if eos:
        (cfg / "EOS.config.json").write_text("{}")
    if old:
        target.mkdir(parents=True)
        (target / "manifest.json").write_text(json.dumps({"version": old}))
    result = server._install_pv_manager_payload()
    if old:
        assert json.loads((Path(result["backup"])/"manifest.json").read_text())["version"] == old
    server._install_pv_manager_payload()
    assert json.loads((target/"manifest.json").read_text())["version"] == server.ASSISTANT_VERSION
    assert all(f.read_bytes() == b"fixture" for f in storage.iterdir())
    assert (cfg / "EOS.config.json").exists() == eos
    assert not (cfg / "addons").exists()


def test_damaged_payload(plant):
    server.PAYLOAD.write_bytes(b"damaged")
    with pytest.raises(RuntimeError, match="Package damaged"):
        server._install_pv_manager_payload()
    assert not plant[1].exists()


def test_publication_failure_restores_old_install(plant, monkeypatch):
    _, target = plant
    target.mkdir(parents=True)
    (target/"previous").write_text("ok")
    def denied(_):
        raise PermissionError("test")
    monkeypatch.setattr(server, "_publish_pv_manager_frontend", denied)
    with pytest.raises(PermissionError):
        server._install_pv_manager_payload()
    assert [f.name for f in target.iterdir()] == ["previous"]


def test_resume_after_process_exit(plant, monkeypatch):
    _, target = plant
    target.mkdir(parents=True)
    (target/"previous").write_text("ok")
    with monkeypatch.context() as m:
        def interrupt(_):
            raise SystemExit
        m.setattr(server, "_publish_pv_manager_frontend", interrupt)
        with pytest.raises(SystemExit):
            server._install_pv_manager_payload()
    assert (server.STATE_DIR/"install-transaction.json").exists()
    result = server._install_pv_manager_payload()
    assert (Path(result["backup"])/"previous").read_text() == "ok"
    assert not (server.STATE_DIR/"install-transaction.json").exists()


def test_explicit_optional_hardware():
    assert not server._new_plant_problem({"skip_inverters": True, "skip_batteries": True})
    assert server._new_plant_problem({"skip_inverters": True})


def test_embedded_checksum():
    payload = ROOT / "pv_manager_setup/rootfs/opt/pv_manager/pv_manager_payload.zip"
    assert hashlib.sha256(payload.read_bytes()).hexdigest() == payload.with_suffix(".sha256").read_text().strip()


def test_local_migration_requires_one_running_app(plant, monkeypatch):
    cfg, target = plant
    monkeypatch.setattr(server, "TOKEN", "test")
    inventory = [{"slug": "local_pv_manager_setup", "state": "started"}]
    def supervisor(route):
        if route == "/addons/self/info":
            return {"slug": "abcdef01_pv_manager_setup"}
        assert route == "/addons"
        return {"addons": inventory}
    monkeypatch.setattr(server, "_api", supervisor)
    draft = cfg / "pv_manager_setup/draft.json"
    draft.parent.mkdir()
    draft.write_text('{"installation_name":"Demo"}')
    with pytest.raises(RuntimeError, match="Stop the other"):
        server._install_pv_manager_payload()
    assert not target.exists()
    inventory[0]["state"] = "stopped"
    server._install_pv_manager_payload()
    assert draft.read_text() == '{"installation_name":"Demo"}'


def test_offline_install_does_not_download(plant, monkeypatch):
    def offline(*args, **kwargs):
        raise AssertionError("Embedded payload must work offline")
    monkeypatch.setattr(server.urllib.request, "urlopen", offline)
    assert server._install_pv_manager_payload()["version"] == server.ASSISTANT_VERSION


def test_supervisor_permission_error_precedes_file_changes(plant, monkeypatch):
    monkeypatch.setattr(server, "TOKEN", "test")
    def denied(path):
        raise PermissionError("test")
    monkeypatch.setattr(server, "_api", denied)
    with pytest.raises(PermissionError):
        server._install_pv_manager_payload()
    assert not plant[1].exists()


def test_unconfirmed_core_backup_blocks_upgrade(plant, monkeypatch):
    cfg, target = plant
    target.mkdir(parents=True)
    (target/"manifest.json").write_text('{"version":"0.5.5.0"}')
    calls = []
    def supervisor(route, *args, **kwargs):
        calls.append(route)
        return {"/addons/self/info":{"slug":"repo_pv_manager_setup"},
                "/addons":{"addons":[]}, "/backups/new/partial":{}}[route]
    monkeypatch.setattr(server, "TOKEN", "test")
    monkeypatch.setattr(server, "_api", supervisor)
    with pytest.raises(RuntimeError, match="backup not confirmed"):
        server._install_pv_manager_payload()
    assert calls[-1] == "/backups/new/partial"
    assert json.loads((target/"manifest.json").read_text())["version"] == "0.5.5.0"
    assert not (cfg/"www").exists()
