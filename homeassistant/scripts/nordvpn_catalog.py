#!/usr/bin/env python3
"""Read-only NordVPN country and WireGuard server catalog for Home Assistant."""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

BASE = "https://api.nordvpn.com/v1"
TIMEOUT = 20
USER_AGENT = "HomeAssistant-NordVPN-Catalog/1.0"


def fetch_json(url: str) -> Any:
    request = urllib.request.Request(
        url,
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status}")
        return json.loads(response.read().decode("utf-8"))


def output(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))


def countries() -> None:
    raw = fetch_json(f"{BASE}/servers/countries")
    if not isinstance(raw, list):
        raise RuntimeError("Invalid country response")

    items: list[dict[str, Any]] = []
    for country in raw:
        try:
            country_id = int(country["id"])
            name = str(country["name"]).strip()
            code = str(country["code"]).strip().upper()
        except (KeyError, TypeError, ValueError):
            continue
        if country_id <= 0 or not name or not code:
            continue
        items.append(
            {
                "id": country_id,
                "name": name,
                "code": code,
                "label": f"{name} ({code}) — {country_id}",
            }
        )

    items.sort(key=lambda item: item["name"].casefold())
    output(
        {
            "ok": True,
            "count": len(items),
            "items": items,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        }
    )


def server_country(server: dict[str, Any]) -> dict[str, Any] | None:
    locations = server.get("locations") or []
    if not isinstance(locations, list):
        return None
    for location in locations:
        country = (location or {}).get("country") or {}
        if country.get("id") is not None:
            return country
    return None


def wireguard_public_key(server: dict[str, Any]) -> str | None:
    for technology in server.get("technologies") or []:
        if technology.get("identifier") != "wireguard_udp":
            continue
        for metadata in technology.get("metadata") or []:
            if metadata.get("name") == "public_key":
                value = str(metadata.get("value") or "")
                return value if len(value) == 44 else None
    return None


def servers(country_id_arg: str) -> None:
    try:
        country_id = int(country_id_arg)
    except ValueError as exc:
        raise RuntimeError("Country ID is not numeric") from exc
    if not 1 <= country_id <= 300:
        raise RuntimeError("Country ID out of range")

    params = {
        "filters[servers_technologies][identifier]": "wireguard_udp",
        "filters[country_id]": str(country_id),
        "limit": "10",
    }
    url = f"{BASE}/servers/recommendations?{urllib.parse.urlencode(params)}"
    raw = fetch_json(url)
    if not isinstance(raw, list):
        raise RuntimeError("Invalid server response")

    items: list[dict[str, Any]] = []
    for server in raw:
        try:
            server_id = int(server["id"])
            name = str(server["name"]).strip()
            hostname = str(server["hostname"]).strip()
            ip = str(server["station"]).strip()
            load = int(server["load"])
        except (KeyError, TypeError, ValueError):
            continue

        country = server_country(server)
        if not country:
            continue
        try:
            returned_country_id = int(country.get("id"))
        except (TypeError, ValueError):
            continue

        # Do not trust the query filter alone: validate the returned country.
        if returned_country_id != country_id:
            continue
        if not name or not hostname or not ip or not wireguard_public_key(server):
            continue

        city_name = ""
        locations = server.get("locations") or []
        if locations:
            city_name = str(((locations[0] or {}).get("country") or {}).get("city", {}).get("name") or "")

        country_name = str(country.get("name") or "")
        country_code = str(country.get("code") or "").upper()
        items.append(
            {
                "id": server_id,
                "name": name,
                "hostname": hostname,
                "ip": ip,
                "load": load,
                "country_id": returned_country_id,
                "country_name": country_name,
                "country_code": country_code,
                "city": city_name,
                "label": f"{name} — {load}% — ID {server_id}",
            }
        )

    items.sort(key=lambda item: (item["load"], item["name"].casefold()))
    output(
        {
            "ok": True,
            "country_id": country_id,
            "count": len(items),
            "items": items,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        }
    )



def active_server(server_id_arg: str) -> None:
    try:
        server_id = int(server_id_arg)
    except ValueError as exc:
        raise RuntimeError("Server ID is not numeric") from exc
    if not 1 <= server_id <= 2_000_000:
        raise RuntimeError("Server ID out of range")

    params = {"limit": "1", "filters[servers.id]": str(server_id)}
    url = f"{BASE}/servers?{urllib.parse.urlencode(params)}"
    raw = fetch_json(url)
    if not isinstance(raw, list) or len(raw) != 1:
        raise RuntimeError("Active server not found")
    server = raw[0]
    try:
        returned_id = int(server["id"])
        name = str(server["name"]).strip()
        hostname = str(server["hostname"]).strip()
        ip = str(server["station"]).strip()
        load = int(server["load"])
    except (KeyError, TypeError, ValueError) as exc:
        raise RuntimeError("Incomplete active server data") from exc
    country = server_country(server)
    if not country:
        raise RuntimeError("Active server country unavailable")
    try:
        country_id = int(country.get("id"))
    except (TypeError, ValueError) as exc:
        raise RuntimeError("Invalid active server country ID") from exc
    locations = server.get("locations") or []
    city = ""
    if locations:
        country_record = (locations[0] or {}).get("country") or {}
        city_record = country_record.get("city") or {}
        city = str(city_record.get("name") or "")
    if returned_id != server_id or not name or not hostname or not ip:
        raise RuntimeError("Active server identity mismatch")
    if not wireguard_public_key(server):
        raise RuntimeError("Active server has no valid WireGuard public key")
    output(
        {
            "ok": True,
            "id": returned_id,
            "name": name,
            "hostname": hostname,
            "ip": ip,
            "load": load,
            "country_id": country_id,
            "country_name": str(country.get("name") or ""),
            "country_code": str(country.get("code") or "").upper(),
            "city": city,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        }
    )


def main() -> int:
    try:
        if len(sys.argv) == 2 and sys.argv[1] == "countries":
            countries()
        elif len(sys.argv) == 3 and sys.argv[1] == "servers":
            servers(sys.argv[2])
        elif len(sys.argv) == 3 and sys.argv[1] == "active":
            active_server(sys.argv[2])
        else:
            raise RuntimeError("Usage: nordvpn_catalog.py countries | servers COUNTRY_ID | active SERVER_ID")
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, RuntimeError) as exc:
        output({"ok": False, "count": 0, "items": [], "error": str(exc)[:240]})
        return 0
    except Exception as exc:  # Fail closed and keep command-line output valid JSON.
        output({"ok": False, "count": 0, "items": [], "error": f"Unexpected error: {type(exc).__name__}"})
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
