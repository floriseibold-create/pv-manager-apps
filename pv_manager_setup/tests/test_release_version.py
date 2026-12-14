"""One packaged version governs the server and rendered UI; assets use installed code."""
import json
from pathlib import Path
from test_service_info import server

ROOT = Path(__file__).resolve().parents[2]


def test_packaged_versions_and_rendered_ui_agree():
    import zipfile
    with zipfile.ZipFile(ROOT / 'pv_manager_setup/rootfs/opt/pv_manager/pv_manager_payload.zip') as archive:
        version = json.loads(archive.read('custom_components/pv_manager/manifest.json'))['version']
    assert server.PAYLOAD_VERSION == version
    version = server.ASSISTANT_VERSION
    assert f'version: "{version}"' in (ROOT / 'pv_manager_setup/config.yaml').read_text()
    html = (ROOT / 'pv_manager_setup/app/index.html').read_text().replace('__SETUP_VERSION__', server.ASSISTANT_VERSION)
    assert f"const SETUP_UI_VERSION='{version}'" in html
    assert f'id="assistantVersion">{version}</span>' in html


def test_frontend_publication_uses_component_version_not_running_assistant(tmp_path, monkeypatch):
    component = tmp_path / 'component'
    (component / 'frontend').mkdir(parents=True)
    (component / 'frontend/pv-manager-cards.js').write_text('new bundle')
    (component / 'frontend/pv-manager-ui-kit.js').write_text('shared visual primitives')
    (component / 'frontend/pv-manager-i18n.js').write_text('shared locale dictionary')
    (component / 'manifest.json').write_text(json.dumps({'version': '9.8.7'}))
    monkeypatch.setattr(server, 'PUBLIC_FRONTEND_BUNDLE', tmp_path / 'www/pv-manager-cards-vold.js')
    result = Path(server._publish_pv_manager_frontend(component))
    assert result.name == 'pv-manager-cards-v987.js'
    assert result.read_text() == 'new bundle'
    assert (result.parent / 'pv-manager-i18n.js').read_text() == 'shared locale dictionary'
    assert not server.PUBLIC_FRONTEND_BUNDLE.exists()
