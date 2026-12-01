"""Bounded TCP checks for explicitly configured, named endpoints."""

from __future__ import annotations

import errno
import ipaddress
import json
import os
import re
import socket
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class ConnectionTarget:
    address: str
    port: int


def configured_targets() -> dict[str, ConnectionTarget]:
    raw = os.environ.get("AETHER_CONNECTION_TARGETS")
    if raw is None:
        return {}
    if len(raw) > 8192:
        raise ValueError("AETHER_CONNECTION_TARGETS exceeds the size limit.")
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ValueError("AETHER_CONNECTION_TARGETS must be a JSON object.") from error
    if not isinstance(value, dict) or not 1 <= len(value) <= 16:
        raise ValueError("Configure between 1 and 16 named connection targets.")
    targets = {}
    for name, endpoint in value.items():
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", name):
            raise ValueError("Connection target names must be short ASCII identifiers.")
        if not isinstance(endpoint, dict) or set(endpoint) != {"address", "port"}:
            raise ValueError("Each connection target requires only address and port.")
        address = endpoint["address"]
        port = endpoint["port"]
        if not isinstance(address, str):
            raise ValueError("Connection target address must be an IP address.")
        try:
            ip = ipaddress.ip_address(address)
        except ValueError as error:
            raise ValueError("Connection targets require literal IP addresses.") from error
        if ip.is_unspecified or ip.is_multicast:
            raise ValueError("Unspecified and multicast addresses are not supported.")
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError("Connection target port must be between 1 and 65535.")
        targets[name] = ConnectionTarget(str(ip), port)
    return targets


def check_connection(name: str, target: ConnectionTarget) -> dict[str, object]:
    observed_at = datetime.now(timezone.utc).isoformat()
    try:
        with socket.create_connection((target.address, target.port), timeout=3):
            status = "connected"
    except TimeoutError:
        status = "timeout"
    except ConnectionRefusedError:
        status = "refused"
    except OSError as error:
        if error.errno == errno.ETIMEDOUT:
            status = "timeout"
        elif error.errno == errno.ECONNREFUSED:
            status = "refused"
        else:
            return {
                "target": name, "address": target.address, "port": target.port,
                "status": "error", "error": str(error)[:300], "observed_at": observed_at,
                "notice": "TCP check only; no login or service identity verified.",
            }
    return {
        "target": name, "address": target.address, "port": target.port,
        "status": status, "observed_at": observed_at,
        "notice": "TCP check only; no login or service identity verified.",
    }
