"""Read-only import adapters. Only allowlisted facts leave the input parser."""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
import math
import re
import sqlite3

import yaml
from profile_aliases import ImportProfiles

MAX_YAML = 1024 * 1024
MAX_DB = 12 * 1024 * 1024
MAX_REQUEST = 19 * 1024 * 1024
KINDS = {"meters": "meter", "chargers": "wallbox", "vehicles": "vehicle", "loadpoints": "loadpoint"}


def _text(value, limit=120):
    return value.strip()[:limit] if isinstance(value, str) else ""


def _number(value, low, high, integer=False):
    if isinstance(value, bool):
        return None
    try:
        n = float(value)
        if not math.isfinite(n) or not low <= n <= high or (integer and not n.is_integer()):
            return None
        return int(n) if integer else n
    except (ValueError, TypeError, OverflowError):
        return None


def _decode(value, limit):
    if not isinstance(value, str) or len(value) > (limit + 2) // 3 * 4:
        raise ValueError("Importdatei ist zu groß oder ungültig.")
    try:
        data = base64.b64decode(value, validate=True)
    except (ValueError, binascii.Error):
        raise ValueError("Ungültige Importdatei.") from None
    if len(data) > limit:
        raise ValueError("Importdatei ist zu groß.")
    return data


def _yaml_config(raw):
    try:
        depth = count = 0
        for event in yaml.parse(raw):
            count += 1
            if count > 30000 or isinstance(event, yaml.AliasEvent):
                raise ValueError("YAML-Aliasse oder zu viele YAML-Knoten werden nicht unterstützt.")
            if isinstance(event, (yaml.MappingStartEvent, yaml.SequenceStartEvent)):
                depth += 1
            if isinstance(event, (yaml.MappingEndEvent, yaml.SequenceEndEvent)):
                depth -= 1
            if depth > 30:
                raise ValueError("YAML ist zu tief verschachtelt.")
        doc = yaml.safe_load(raw)
    except yaml.YAMLError:
        raise ValueError("Ungültige evcc-YAML-Datei.") from None
    if not isinstance(doc, dict):
        raise ValueError("evcc-YAML muss eine Konfiguration enthalten.")
    return doc


def _db_config(raw):
    # Modern evcc stores device configurations in configs.value as JSON.
    # Never open an uploaded DB on disk, execute its SQL, or query views.
    if not raw.startswith(b"SQLite format 3\x00"):
        raise ValueError("Keine SQLite-Datenbank. Bitte evcc.db aus dem Backup wählen.")
    conn = sqlite3.connect(":memory:")
    try:
        conn.deserialize(raw)
        conn.execute("PRAGMA trusted_schema=OFF")
        conn.execute("PRAGMA query_only=ON")
        budget = 10000
        def limit():
            nonlocal budget
            budget -= 1
            return budget <= 0
        conn.set_progress_handler(limit, 1000)
        if not conn.execute("SELECT 1 FROM sqlite_schema WHERE name='configs' AND type='table' AND upper(ltrim(sql)) LIKE 'CREATE TABLE %'").fetchone():
            raise ValueError("Nicht unterstütztes evcc-Datenbankschema (configs fehlt).")
        cols = {r[1] for r in conn.execute("PRAGMA table_info(configs)")}
        if not {"id", "class", "type", "value"} <= cols:
            raise ValueError("Älteres evcc-Datenbankschema: bitte evcc aktualisieren oder YAML verwenden.")
        title = "title" if "title" in cols else "NULL"
        disabled = "disable" if "disable" in cols else "0"
        rows = conn.execute(f"SELECT id, class, type, value, {title}, {disabled} FROM configs WHERE class IN (1,2,3,5) ORDER BY id LIMIT 513").fetchall()
        if len(rows) > 512:
            raise ValueError("Zu viele Geräte in der evcc-Datenbank.")
        out = {k: [] for k in KINDS}
        classes = {1: "chargers", 2: "meters", 3: "vehicles", 5: "loadpoints"}
        for ident, cls, typ, value, title, disabled in rows:
            if not isinstance(ident, int) or not isinstance(value, str) or len(value) > MAX_YAML:
                raise ValueError("Nicht unterstützter evcc-Gerätedatensatz.")
            try:
                item = json.loads(value)
            except (ValueError, RecursionError):
                raise ValueError("Ungültiger evcc-Gerätedatensatz.") from None
            if not isinstance(item, dict):
                raise ValueError("Ungültiger evcc-Gerätedatensatz.")
            out[classes[cls]].append({**item, "type": typ, "name": f"db:{ident}", "title": title or item.get("title"), "deviceDisable": bool(disabled) or item.get("deviceDisable", False)})
        return out
    except sqlite3.Error:
        raise ValueError("evcc-Datenbank nicht lesbar oder Schema nicht unterstützt.") from None
    finally:
        conn.close()


def _connection(item, known_modbus=False):
    host = _text(item.get("host"), 255)
    # No URLs, credentials, shell fragments or implicit serial-to-TCP conversion.
    if not host or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.:-]{0,254}", host):
        return {}
    transport = _text(item.get("modbus")).lower()
    if transport not in {"tcpip", ""} or item.get("device"):
        return {}
    # Only import TCP details for explicitly Modbus devices. HTTP/cloud devices
    # keep their host as a review fact, not as a fabricated Modbus connection.
    if not transport and not known_modbus:
        return {}
    port = _number(item.get("port", 502), 1, 65535, True)
    unit = _number(item.get("id", 1), 1, 247, True)
    if port is None or unit is None:
        return {}
    return {"host": host, "port": port, "unit": unit, "source": "evcc_import", "modbus_type": "tcp"}


def _ref(kind, name):
    return "import_" + kind + "_" + hashlib.sha256(name.encode()).hexdigest()[:20]


def _evcc(files, profiles):
    catalog = ImportProfiles()
    documents = []
    if files.get("yaml"):
        documents.append(_yaml_config(_decode(files["yaml"], MAX_YAML)))
    if files.get("db"):
        documents.append(_db_config(_decode(files["db"], MAX_DB)))
    if not documents:
        raise ValueError("Bitte evcc.yaml oder evcc.db auswählen.")
    entries = {k: {} for k in KINDS}
    usage_by_ref = {}
    warnings = ["evcc vor einer aktiven Regelung bzw. bei exklusivem Modbus-Zugriff stoppen. Der Import verändert evcc nicht.",
                "Profile und Gerätezuordnung prüfen; Zugangsdaten werden nicht übernommen.",
                "Netzsensoren und Ladegrenzen sind zunächst Prüfinformationen. Tarife werden noch nicht übernommen. Keine fremden Steuerbefehle werden übernommen."]
    for doc in documents:
        site = doc.get("site")
        meters = site.get("meters", {}) if isinstance(site, dict) else {}
        if isinstance(meters, dict):
            for usage in ("grid", "pv", "battery"):
                refs = meters.get(usage, [])
                for ref in refs if isinstance(refs, list) else [refs]:
                    if isinstance(ref, str):
                        usage_by_ref.setdefault(ref, set()).add(usage)
        for group in KINDS:
            rows = doc.get(group, [])
            if rows is None:
                rows = []
            if not isinstance(rows, list) or len(rows) > 512:
                raise ValueError("Nicht unterstützte evcc-Geräteliste.")
            for index, row in enumerate(rows):
                if not isinstance(row, dict):
                    raise ValueError("Nicht unterstützter evcc-Geräteeintrag.")
                name = _text(row.get("name")) or f"{group}-{index+1}"
                if row.get("deviceDisable") is True or row.get("disable") is True:
                    warnings.append(f"Deaktiviertes Gerät ausgelassen: {name}.")
                    continue
                if name in entries[group]:
                    warnings.append("Mehrfacher Gerätename erkannt; erste Definition beibehalten, bitte abgleichen.")
                    continue
                entries[group][name] = row
    if sum(map(len, entries.values())) > 512:
        raise ValueError("Zu viele Geräte für einen Import.")
    devices, review = [], []
    for group in ("meters", "chargers", "vehicles"):
        for name, item in entries[group].items():
            template = _text(item.get("template") or item.get("type")).lower()
            usages = usage_by_ref.get(name, set()) | ({_text(item.get("usage")).lower()} if item.get("usage") else set())
            title = _text(item.get("title")) or name
            kind = KINDS[group]
            source_kinds = ('inverter', 'battery') if kind == 'meter' else (catalog.charger_kinds(template) or ('wallbox',)) if kind == 'wallbox' else ('vehicle',)
            connection = _connection(item, catalog.source_modbus(template, source_kinds))
            facts = {}
            host = _text(item.get("host"), 255)
            if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.:-]{0,254}", host):
                facts["host"] = host
            for field, low, high in (("port", 1, 65535), ("id", 1, 247)):
                value = _number(item.get(field), low, high, True)
                if value is not None:
                    facts[field] = value
            if _text(item.get("modbus")).lower() in {"tcpip", "rs485", "rs485tcpip", "udp"}:
                facts["modbus"] = _text(item.get("modbus")).lower()
            for key, low, high in (("capacity", 0.1, 10000), ("minsoc", 0, 100), ("maxsoc", 0, 100), ("maxchargepower", 0, 1000000), ("maxdischargepower", 0, 1000000), ("maxacpower", 0, 1000000), ("mincurrent", 0, 1000), ("maxcurrent", 0, 1000), ("phases", 0, 3)):
                value = _number(item.get(key), low, high)
                if value is not None:
                    facts[key] = value
            if item.get("device") or _text(item.get("modbus")).lower() == "rs485tcpip":
                warnings.append(f"Serielle Verbindung bei {title} bitte manuell konfigurieren; kein TCP-Ersatz.")
            if kind == "meter":
                choices = []
                if "pv" in usages:
                    choices.append("inverter")
                if "battery" in usages:
                    choices.append("battery")
                if "grid" in usages or not choices:
                    review.append({"name": title, "template": template, "usage": ", ".join(sorted(usages)) or "unbekannt", "facts": facts, "connection": connection,
                                   "profile_candidates": sorted({p for k in ("inverter", "battery") for p in catalog.resolve(template, k, profiles).candidates})})
            elif kind == "wallbox":
                if catalog.requires_review("charger", template):
                    review.append({"name": title, "template": template, "usage": "Heizgerät / manuell prüfen", "facts": facts, "connection": connection})
                    continue
                choices = list(source_kinds)
                if len(choices) > 1:
                    review.append({"name": title, "template": template, "usage": "Geräteart manuell prüfen", "facts": facts, "connection": connection,
                                   "profile_candidates": sorted({p for k in choices for p in catalog.resolve(template, k, profiles).candidates})})
                    continue
            else:
                choices = [kind]
            for target_kind in choices:
                match = catalog.resolve(template, target_kind, profiles)
                profile = match.profile
                device = {"id": _ref(target_kind, name), "kind": target_kind, "name": title, "source_ref": name,
                          "template": template, "profile": profile, "facts": facts,
                          "profile_candidates": list(match.candidates),
                          "profile_match": "exact" if profile else "review" if match.candidates else "unmapped"}
                if connection and profile and match.transport == "modbus":
                    device["connection"] = connection
                    device["connection_profile"] = profile
                if not profile:
                    warnings.append(f"Geräteprofil manuell wählen: {title} ({target_kind}).")
                if target_kind == "battery":
                    lo, hi = facts.get("minsoc"), facts.get("maxsoc")
                    if lo is not None and hi is not None and lo < hi:
                        device["battery_limits_suggestion"] = {"managed_min_soc": lo, "managed_max_soc": hi}
                devices.append(device)
    # Link only explicit unambiguous references. Never infer identity by list index.
    wallboxes = {d["source_ref"]: d for d in devices if d["kind"] == "wallbox"}
    vehicles = {d["source_ref"]: d for d in devices if d["kind"] == "vehicle"}
    links = {}
    for item in entries["loadpoints"].values():
        charger, vehicle = _text(item.get("charger")), _text(item.get("vehicle"))
        wallbox = wallboxes.get(charger)
        if wallbox:
            for field in ("mincurrent", "maxcurrent", "phases"):
                value = _number(item.get(field), 0, 3 if field == "phases" else 1000)
                if value is not None:
                    wallbox["facts"][field] = value
        if wallbox and vehicle in vehicles:
            links.setdefault(vehicle, set()).add(wallbox["id"])
    for vehicle, ids in links.items():
        if len(ids) == 1:
            vehicles[vehicle]["wallbox_id"] = next(iter(ids))
        else:
            warnings.append("Fahrzeug mehreren Ladepunkten zugeordnet; bitte manuell verknüpfen.")
    if not devices:
        warnings.append("Keine übernehmbaren PV-, Batterie-, Wallbox- oder Fahrzeuggeräte gefunden. Grid-/unbekannte Zähler unten prüfen.")
    return {"source": "evcc", "upstream_tree": catalog.upstream_tree, "devices": devices, "review": review, "warnings": list(dict.fromkeys(warnings))}


ADAPTERS = {"evcc": _evcc}


def preview_import(source, files, profiles):
    if not isinstance(source, str) or source not in ADAPTERS or not isinstance(files, dict):
        raise ValueError("Nicht unterstützte Importquelle.")
    try:
        return ADAPTERS[source](files, profiles)
    except (ValueError, RuntimeError) as exc:
        # Only messages authored by this module are safe to expose; parser errors
        # are sanitized at their boundary.
        if isinstance(exc, (UnicodeError, json.JSONDecodeError)):
            raise ValueError("Importdatei nicht lesbar.") from None
        raise
    except (TypeError, KeyError, AttributeError, RecursionError, OverflowError):
        raise ValueError("Nicht unterstützte Importstruktur.") from None
