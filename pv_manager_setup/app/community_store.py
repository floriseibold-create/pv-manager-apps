"""Check and install a profile's integration through Home Assistant's community store."""
from __future__ import annotations

import re
from typing import Any, Callable


class StoreCommandError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message or code)
        self.code = code


def repository_name(url: str) -> str:
    match = re.fullmatch(r"https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)/?", url.strip(), re.I)
    if not match:
        raise ValueError("Im Geräteprofil fehlt eine gültige GitHub-Repository-Adresse.")
    name = match[1].removesuffix(".git")
    if any(part in {"", ".", ".."} for part in name.split("/")):
        raise ValueError("Ungültiger Repository-Name im Geräteprofil.")
    return name


def find_repository(rows: Any, name: str) -> dict[str, Any] | None:
    if not isinstance(rows, list) or any(not isinstance(r, dict) or not r.get("full_name") for r in rows):
        raise RuntimeError("Die Repository-Liste konnte nicht ausgewertet werden.")
    for row in rows:
        if row["full_name"].casefold() == name.casefold():
            if row.get("category") != "integration" or not row.get("id"):
                raise RuntimeError(f"{name} ist nicht als installierbare Integration eingetragen.")
            return row
    return None


def prepare_repository(url: str, domain: str, approval: str, command: Callable) -> dict | None:
    """None means neither command namespace exists. Only the caller selects a direct fallback."""
    name = repository_name(url)
    for store in ("marketplace", "hacs"):
        listing = {"type": f"{store}/repositories/list"}
        try:
            rows = command(listing)
        except StoreCommandError as exc:
            if exc.code == "unknown_command":
                continue
            raise
        break
    else:
        return None

    row = find_repository(rows, name)
    key = f"{store}:{name.casefold()}"
    details = {"store": store, "repository": "https://github.com/" + name, "domain": domain}
    if row is None:
        if approval != key:
            return {**details, "action": "confirm_repository", "approval_key": key,
                    "ready": False, "restart_required": False}
        try:
            command({"type": f"{store}/repositories/add", "repository": details["repository"],
                     "category": "integration"}, timeout=90)
        except (RuntimeError, OSError):
            # Another client may have completed registration while this request was in flight.
            if find_repository(command(listing), name) is None:
                raise
        row = find_repository(command(listing), name)
        if row is None:
            raise RuntimeError(f"Die Eintragung von {name} wurde nicht bestätigt. Prüfe den Community-Katalog in Home Assistant.")
    if row.get("domain") and row["domain"] != domain:
        raise RuntimeError(f"{name} meldet eine andere Integrationsdomain als das Geräteprofil.")
    if not row.get("installed"):
        operation = "install" if store == "marketplace" else "download"
        command({"type": f"{store}/repository/{operation}", "repository": str(row["id"])}, timeout=120)
    return {**details, "action": "community_component_installed", "ready": False, "restart_required": True}
