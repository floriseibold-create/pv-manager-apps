from __future__ import annotations

import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[2]
INTEGRATION = ROOT / "custom_components" / "pv_manager"
PAYLOAD = ROOT / "pv_manager_setup" / "rootfs" / "opt" / "pv_manager" / "pv_manager_payload.zip"
SETUP_CONFIG = ROOT / "pv_manager_setup" / "config.yaml"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _setup_version() -> str:
    for line in SETUP_CONFIG.read_text(encoding="utf-8").splitlines():
        if line.startswith("version:"):
            return line.split(":", 1)[1].strip().strip('"').strip("'")
    raise AssertionError("Setup Assistant version missing")


def test_embedded_payload_matches_release_integration_exactly():
    assert PAYLOAD.is_file(), "Setup Assistant embedded PV Manager payload is missing"

    outer_files = {
        path.relative_to(ROOT).as_posix(): path
        for path in INTEGRATION.rglob("*")
        if path.is_file()
        and not {"__pycache__", ".pytest_cache", ".ruff_cache"}.intersection(path.parts)
        and path.suffix not in {".pyc", ".pyo"}
    }

    with zipfile.ZipFile(PAYLOAD) as archive:
        payload_names = set(archive.namelist())
        assert payload_names == set(outer_files), (
            "Embedded Setup Assistant payload file set differs from release integration"
        )

        for relative, path in outer_files.items():
            assert _sha256(archive.read(relative)) == _sha256(path.read_bytes()), (
                f"Embedded payload is stale for {relative}"
            )

        manifest = json.loads(
            archive.read("custom_components/pv_manager/manifest.json").decode("utf-8")
        )

    release_manifest = json.loads((INTEGRATION / "manifest.json").read_text(encoding="utf-8"))
    release = json.loads((ROOT / "pv_manager_setup/app/release_version.json").read_text())
    assert manifest["version"] == release_manifest["version"] == release.get("payload_version", release["version"])
    assert release["version"] == _setup_version()
