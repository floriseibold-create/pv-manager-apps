"""Bounded extraction for every layer of an uploaded update bundle."""
from __future__ import annotations

from pathlib import Path
import stat
from zipfile import ZipFile


def validate_archive(
    archive: ZipFile, destination: Path, *, maximum_bytes: int,
    maximum_entries: int = 10000,
) -> None:
    """Reject unsafe or oversized archives before reading any member."""
    root = destination.resolve()
    entries = archive.infolist()
    if len(entries) > maximum_entries:
        raise RuntimeError("Update-ZIP enthält zu viele Dateien")
    total = 0
    targets: set[Path] = set()
    for item in entries:
        total += item.file_size
        if item.file_size < 0 or total > maximum_bytes:
            raise RuntimeError("Entpackter Upload ist unerwartet groß")
        mode = (item.external_attr >> 16) & 0o170000
        if mode not in (0, stat.S_IFREG, stat.S_IFDIR):
            raise RuntimeError("Nur normale Dateien und Verzeichnisse sind in Update-ZIPs erlaubt")
        if item.flag_bits & 1:
            raise RuntimeError("Verschlüsselte Update-ZIPs sind nicht erlaubt")
        # Reject rather than silently sanitise paths. Backslashes are also
        # rejected so the same bundle has one unambiguous path interpretation.
        name = item.filename
        if "\\" in name or "\x00" in name or Path(name).is_absolute():
            raise RuntimeError("Unsicherer Dateipfad im Update-ZIP")
        if ".." in Path(name).parts:
            raise RuntimeError("Unsicherer Dateipfad im Update-ZIP")
        target = (root / name).resolve()
        if not target.is_relative_to(root) or target == root or target in targets:
            raise RuntimeError("Unsicherer oder doppelter Dateipfad im Update-ZIP")
        targets.add(target)


def extract_archive(
    archive: ZipFile, destination: Path, *, maximum_bytes: int,
    maximum_entries: int = 10000,
) -> None:
    """Validate first, then bound the actual bytes read as well as ZIP metadata."""
    validate_archive(archive, destination, maximum_bytes=maximum_bytes,
                     maximum_entries=maximum_entries)
    root = destination.resolve()
    written = 0
    for item in archive.infolist():
        target = root / item.filename
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(item) as source, target.open("xb") as output:
            while chunk := source.read(min(1024 * 1024, maximum_bytes - written + 1)):
                written += len(chunk)
                if written > maximum_bytes:
                    raise RuntimeError("Entpackter Upload ist unerwartet groß")
                output.write(chunk)
