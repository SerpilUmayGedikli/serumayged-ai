"""Read-only, dependency-free local resource snapshot for Phase 21."""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import platform
import shutil
import socket
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Snapshot:
    cpu_count: int
    disk_free_mib: int
    disk_total_mib: int
    hostname: str
    memory_available_mib: int | None
    memory_total_mib: int | None
    platform: str


def windows_memory() -> tuple[int | None, int | None]:
    """Read Windows physical-memory counters without changing host state."""
    if platform.system() != "Windows":
        return None, None
    class MemoryStatus(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("memory_load", ctypes.c_ulong),
                    ("total_phys", ctypes.c_ulonglong), ("avail_phys", ctypes.c_ulonglong),
                    ("total_page", ctypes.c_ulonglong), ("avail_page", ctypes.c_ulonglong),
                    ("total_virtual", ctypes.c_ulonglong), ("avail_virtual", ctypes.c_ulonglong),
                    ("avail_extended_virtual", ctypes.c_ulonglong)]
    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return None, None
    return status.avail_phys // 1024**2, status.total_phys // 1024**2


def docker_client_version() -> str | None:
    try:
        result = subprocess.run(["docker", "version", "--format", "{{.Client.Version}}"], capture_output=True, text=True, timeout=5, check=False)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() or None


def capture(path: Path) -> dict[str, Any]:
    usage = shutil.disk_usage(path.anchor)
    available, total = windows_memory()
    snapshot = Snapshot(os.cpu_count() or 0, usage.free // 1024**2, usage.total // 1024**2, socket.gethostname(), available, total, platform.platform())
    return {"snapshot": asdict(snapshot), "docker_client_version": docker_client_version(), "scope": "read-only"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Capture read-only local resource facts.")
    parser.add_argument("--output", type=Path, help="Optional repository-local JSON evidence path")
    args = parser.parse_args()
    report = capture(Path.cwd())
    encoded = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded + "\n", encoding="utf-8")
    print(encoded)
