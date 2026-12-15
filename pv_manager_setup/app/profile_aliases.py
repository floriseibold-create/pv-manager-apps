"""Declarative import extensions for the shipped device profile library.

The importer knows source roles, not manufacturers. XML aliases reference
existing profile IDs and may only suggest a profile of the appropriate kind.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from xml.etree import ElementTree as ET

KINDS = {"inverter": "meter", "battery": "meter", "wallbox": "charger",
         "heat_pump": "charger", "appliance": "charger", "vehicle": "vehicle"}
TOKEN = re.compile(r"[a-z0-9][a-z0-9_.-]*")


@dataclass(frozen=True)
class Alias:
    profile: str
    kind: str
    template: str
    selection: str
    transport: str
    upstream_file: str


@dataclass(frozen=True)
class Match:
    profile: str = ""
    candidates: tuple[str, ...] = ()
    transport: str = "none"


class ImportProfiles:
    def __init__(self, path: Path | None = None):
        root = ET.parse(path or Path(__file__).with_name("import_profiles") / "evcc.xml").getroot()
        if root.tag != "importProfiles" or root.get("source") != "evcc" or root.get("version") != "1":
            raise ValueError("Unbekanntes Importprofil-Schema.")
        self.upstream_tree = root.get("upstreamTree", "")
        self.aliases: dict[tuple[str, str], list[Alias]] = {}
        self.review: set[tuple[str, str]] = set()
        seen: set[tuple[str, str, str]] = set()
        for p in root.findall("profile"):
            pid, kind = p.get("id", ""), p.get("kind", "")
            if not TOKEN.fullmatch(pid) or kind not in KINDS:
                raise ValueError("Ungültiges Importprofil.")
            for a in p.findall("alias"):
                name = a.get("template", "")
                selection = a.get("selection", "")
                transport = a.get("transport", "")
                upstream = a.get("upstreamFile", "")
                key = (kind, name, pid)
                if (not TOKEN.fullmatch(name) or selection not in {"auto", "review"}
                        or transport not in {"none", "modbus"}
                        or not upstream.startswith(f"templates/definition/{KINDS[kind]}/")
                        or not upstream.endswith(".yaml") or key in seen):
                    raise ValueError("Ungültiger oder doppelter Importalias.")
                seen.add(key)
                self.aliases.setdefault((kind, name), []).append(
                    Alias(pid, kind, name, selection, transport, upstream))
        for r in root.findall("review"):
            cat, name = r.get("category", ""), r.get("template", "")
            if cat not in KINDS.values() or not TOKEN.fullmatch(name):
                raise ValueError("Ungültiger Import-Prüfeintrag.")
            self.review.add((cat, name))

    def resolve(self, template: str, kind: str, profiles: dict[str, str]) -> Match:
        aliases = self.aliases.get((kind, template), [])
        candidates = tuple(sorted({a.profile for a in aliases if profiles.get(a.profile) == kind}))
        # Do not silently downgrade an ambiguous source to the only locally
        # installed candidate. The original catalogue ambiguity still matters.
        if len(aliases) == 1 and len(candidates) == 1 and aliases[0].selection == "auto":
            return Match(candidates[0], candidates, aliases[0].transport)
        return Match(candidates=candidates)

    def charger_kinds(self, template: str) -> tuple[str, ...]:
        return tuple(k for k in ("wallbox", "heat_pump", "appliance") if (k, template) in self.aliases)

    def requires_review(self, category: str, template: str) -> bool:
        return (category, template) in self.review

    def source_modbus(self, template: str, kinds: tuple[str, ...]) -> bool:
        return any(a.transport == "modbus" for k in kinds for a in self.aliases.get((k, template), []))
