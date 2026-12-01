"""Read-only, dependency-free local resource snapshot for Phase 21.

Privacy (REL-04, 2026-12-01): the real computer name is not recorded by default; the snapshot carries the fixed
label HOST_LABEL instead. Pass --show-hostname to record the real name for a local, uncommitted check.
"""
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

HOST_LABEL = "lab-host"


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


def capture(path: Path, show_hostname: bool = False) -> dict[str, Any]:
    usage = shutil.disk_usage(path.anchor)
    available, total = windows_memory()
    host = socket.gethostname() if show_hostname else HOST_LABEL
    snapshot = Snapshot(os.cpu_count() or 0, usage.free // 1024**2, usage.total // 1024**2, host, available, total, platform.platform())
    return {"snapshot": asdict(snapshot), "docker_client_version": docker_client_version(), "scope": "read-only"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Capture read-only local resource facts.")
    parser.add_argument("--output", type=Path, help="Optional repository-local JSON evidence path")
    parser.add_argument("--show-hostname", action="store_true", help=f"Record the real computer name instead of '{HOST_LABEL}' (do not commit such output)")
    args = parser.parse_args()
    report = capture(Path.cwd(), show_hostname=args.show_hostname)
    encoded = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded + "\n", encoding="utf-8")
    print(encoded)
