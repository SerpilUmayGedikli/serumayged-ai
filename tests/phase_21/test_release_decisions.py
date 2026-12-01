"""Offline checks for the owner release decisions REL-01, REL-03 and REL-04 (recorded 2026-12-01).

1. REL-01: LICENSE is the MIT text and the README links to it.
2. REL-03: the README carries the AI-assistance statement.
3. REL-04: resource-monitor.py records a fixed host label unless --show-hostname is given; the committed snapshot holds
   no computer name; the local computer and user names of the machine running this test appear in no tracked text file.
Nothing is written; no network, Docker or WSL command is run.
"""
from __future__ import annotations

import getpass
import importlib.util
import json
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def text(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


# 1. licence
lic = text("LICENSE")
assert lic.startswith("MIT License") and "Permission is hereby granted, free of charge" in lic, "LICENSE must be the MIT text"
assert "Copyright (c) 2026" in lic
readme = text("README.md")
assert "## License" in readme and "(LICENSE)" in readme, "README must link the licence"

# 2. AI-assistance statement
assert "## AI assistance" in readme and "Co-Authored-By" in readme, "README must state AI assistance (REL-03)"

# 3a. monitor: fixed label by default, real name only on request
spec = importlib.util.spec_from_file_location("resource_monitor", ROOT / "operations" / "phase-21" / "resource-monitor.py")
mon = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mon  # dataclasses resolves annotations through sys.modules
spec.loader.exec_module(mon)
assert mon.HOST_LABEL == "lab-host"
assert mon.capture(ROOT)["snapshot"]["hostname"] == "lab-host", "default snapshot must not contain the computer name"
assert mon.capture(ROOT, show_hostname=True)["snapshot"]["hostname"] == socket.gethostname()
assert "--show-hostname" in text("operations/phase-21/resource-monitor.py")

# 3b. committed snapshots carry no computer name
for snap in ("resource-snapshot.json", "phase-21.13-resource-snapshot.json"):
    data = json.loads(text(f"operations/phase-21/environment-inventory/{snap}"))
    assert data["snapshot"]["hostname"].startswith("REDACTED"), f"{snap}: hostname must be masked"

# 3c. the names of the machine running the test are absent from tracked text files
local_names = {n.lower() for n in (socket.gethostname(), getpass.getuser()) if n and len(n) >= 4}
tracked = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8").split("\0")
hits = []
for rel in filter(None, tracked):
    path = ROOT / rel
    if not path.is_file():
        continue
    try:
        body = path.read_text(encoding="utf-8").lower()
    except (UnicodeDecodeError, OSError):
        continue
    hits += [rel for n in local_names if n in body]
assert not hits, f"local computer/user name found in tracked files: {sorted(set(hits))}"

print("PASS release decisions REL-01/REL-03/REL-04 (licence, AI statement, identifier masking; static)")
