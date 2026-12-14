"""Malicious updates and requests are rejected before side effects."""
from email.message import Message
import io
import json
import stat
from unittest.mock import Mock
import zipfile

import pytest

from test_service_info import server
from archive_validation import extract_archive


@pytest.mark.parametrize("method", ["do_GET", "do_POST"])
@pytest.mark.parametrize("peer", ["127.0.0.1", "172.30.32.3", "192.168.1.5", "::1", "invalid"])
def test_untrusted_peer_is_rejected_before_routing_or_body(method, peer):
    handler = server.Handler.__new__(server.Handler)
    handler.client_address = (peer, 1234)
    handler.path = "/api/restart"
    handler.headers = Message()
    handler.headers["X-Forwarded-For"] = "172.30.32.2"
    handler.headers["X-Real-IP"] = "172.30.32.2"
    handler._json = Mock()
    handler._body = Mock(side_effect=AssertionError("Untrusted request body was read"))
    getattr(handler, method)()
    assert handler._json.call_args.args[1] == 403
    handler._body.assert_not_called()


@pytest.mark.parametrize("peer", ["172.30.32.2", "::ffff:172.30.32.2"])
def test_real_ingress_peer_is_accepted(peer):
    handler = server.Handler.__new__(server.Handler)
    handler.client_address = (peer, 1234)
    handler._json = Mock()
    assert handler._allow_ingress()
    handler._json.assert_not_called()


@pytest.mark.parametrize("name", ["../outside", "/absolute", "folder/../../outside", "folder\\outside"])
def test_unsafe_paths_are_rejected_before_extraction(tmp_path, name):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("ordinary", "valid")
        archive.writestr(name, "bad")
    with zipfile.ZipFile(data) as archive:
        with pytest.raises(RuntimeError, match="Dateipfad"):
            extract_archive(archive, tmp_path / "output", maximum_bytes=1024)
    assert not (tmp_path / "output").exists()


def test_symbolic_link_is_rejected_before_extraction(tmp_path):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        link = zipfile.ZipInfo("link")
        link.create_system = 3
        link.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(link, "../outside")
    with zipfile.ZipFile(data) as archive:
        with pytest.raises(RuntimeError, match="normale Dateien"):
            extract_archive(archive, tmp_path / "output", maximum_bytes=1024)
    assert not (tmp_path / "output").exists()


def test_nested_compressed_payload_is_checked_before_member_read(tmp_path, monkeypatch):
    inner = io.BytesIO()
    manifest = json.dumps({"domain": "pv_manager", "version": "0.5.4.0"})
    with zipfile.ZipFile(inner, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("custom_components/pv_manager/manifest.json", manifest)
        archive.writestr("custom_components/pv_manager/bomb.txt", b"X" * 96 * 1024)
    outer = io.BytesIO()
    with zipfile.ZipFile(outer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("custom_components/pv_manager/manifest.json", manifest)
        archive.writestr("pv_manager_setup/config.yaml", 'slug: pv_manager_setup\nversion: "0.5.4.0"\n')
        archive.writestr("pv_manager_setup/rootfs/opt/pv_manager/pv_manager_payload.zip", inner.getvalue())
    reads = []
    original_read = zipfile.ZipFile.read

    def track_read(self, name, *args, **kwargs):
        reads.append(str(name))
        return original_read(self, name, *args, **kwargs)

    monkeypatch.setattr(server, "MAX_UPLOAD_UNCOMPRESSED", 32 * 1024)
    monkeypatch.setattr(server, "CONFIG_DIR", tmp_path / "config")
    monkeypatch.setattr(zipfile.ZipFile, "read", track_read)
    with pytest.raises(RuntimeError, match="unerwartet groß"):
        server._install_uploaded_pv_manager_zip(outer.getvalue())
    assert reads == []
    assert not (tmp_path / "config").exists()


def test_regular_archive_extracts_with_its_exact_budget(tmp_path):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("dir/file", b"payload")
    with zipfile.ZipFile(data) as archive:
        extract_archive(archive, tmp_path / "output", maximum_bytes=7)
    assert (tmp_path / "output/dir/file").read_bytes() == b"payload"
