"""Offline/read-only readiness assessment; it never starts services."""
from __future__ import annotations

import json
import socket
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "operations/phase-21/service-registry.json"


def port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client:
        client.settimeout(0.25)
        return client.connect_ex(("127.0.0.1", port)) == 0


def assess() -> dict[str, Any]:
    services = json.loads(REGISTRY.read_text(encoding="utf-8"))["services"]
    items = []
    for service in services:
        occupied = [port for port in service["ports"] if port_open(port)]
        state = "AWAITING_APPROVAL" if service["approval_required"] else "READY_FOR_SAFE_LOCAL_TEST"
        if occupied:
            state = "BLOCKED_PORT_CONFLICT"
        items.append({"id": service["id"], "state": state, "occupied_ports": occupied, "approval_required": service["approval_required"]})
    return {"scope": "read-only", "services": items}


if __name__ == "__main__":
    print(json.dumps(assess(), indent=2))
