"""Resolve standard and HACS content_in_root integration archives."""
from __future__ import annotations

import json
import re
from pathlib import Path


def component_source(root: Path, domain: str) -> Path:
    if not re.fullmatch(r"[a-z0-9_]+", domain):
        raise RuntimeError("Invalid integration domain")
    # GitHub branch archives have a single top-level repository directory.
    candidates = list(root.glob(f"**/custom_components/{domain}/manifest.json"))
    if not candidates:
        for directory in (root, *sorted(p for p in root.iterdir() if p.is_dir())):
            config = directory / "hacs.json"
            manifest = directory / "manifest.json"
            if not (config.is_file() and manifest.is_file()):
                continue
            metadata = json.loads(config.read_text(encoding="utf-8"))
            if isinstance(metadata, dict) and metadata.get("content_in_root") is True:
                candidates.append(manifest)
    if len(candidates) != 1:
        raise RuntimeError(f"Expected exactly one component for {domain}; found {len(candidates)}")
    manifest = candidates[0]
    metadata = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(metadata, dict) or metadata.get("domain") != domain:
        raise RuntimeError(f"Repository manifest domain does not match {domain}")
    return manifest.parent
