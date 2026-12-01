"""Regression test for the ontology extractor's YAML subset parser (stdlib only, runs without rdflib).

Found on 2026-12-01: the Phase 21.30b FreeRADIUS entrypoint in labs/dc01-identity/docker-compose.yml uses a YAML
literal block scalar ("- |"). extract.py did not support block scalars and stopped with YamlSubsetError, and
test_ontology.py did not notice because it is skipped where rdflib/pyshacl are missing.

1. Every tracked Compose file that extract.py reads parses.
2. Block scalars: literal and folded, with and without "-" chomping; "#" inside a block is kept.
3. A fresh extraction is deterministic and equals the committed generated/sgai-abox.nt.
Nothing in the repository is written; the extraction goes to a temporary directory.
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXTRACT = ROOT / "architecture" / "ontology" / "agents" / "extract.py"
spec = importlib.util.spec_from_file_location("sgai_extract", EXTRACT)
ex = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = ex
spec.loader.exec_module(ex)

# 1. all compose inputs parse
files = ex.tracked_compose_files()
assert "labs/dc01-identity/docker-compose.yml" in files, files
for rel in files:
    ex.parse_compose_subset((ROOT / rel).read_text(encoding="utf-8"))
dc01 = ex.parse_compose_subset((ROOT / "labs/dc01-identity/docker-compose.yml").read_text(encoding="utf-8"))
entry = dc01["services"]["freeradius"]["entrypoint"]
assert entry[:2] == ["/bin/sh", "-c"] and len(entry) == 3, entry
assert entry[2].startswith("set -e\n") and entry[2].endswith("exec /docker-entrypoint.sh freeradius\n"), entry[2]
assert dc01["services"]["freeradius"]["restart"] == "no" and "networks" in dc01, "keys after the block must still parse"

# 2. block scalar forms
sample = """services:
  a:
    command: |
      echo one   # kept, not a comment
      echo two

    literal_strip: |-
      x
      y
    folded: >
      a
      b
    list:
      - |
        inner
      - plain
    after: ok
"""
doc = ex.parse_compose_subset(sample)["services"]["a"]
assert doc["command"] == "echo one   # kept, not a comment\necho two\n", repr(doc["command"])
assert doc["literal_strip"] == "x\ny", repr(doc["literal_strip"])
assert doc["folded"] == "a b\n", repr(doc["folded"])
assert doc["list"] == ["inner\n", "plain"], doc["list"]
assert doc["after"] == "ok"

# 3. deterministic and equal to the committed data
committed = (ROOT / "architecture/ontology/generated/sgai-abox.nt").read_bytes().replace(b"\r\n", b"\n")
with tempfile.TemporaryDirectory() as tmp:
    outs = [Path(tmp) / f"run{i}.nt" for i in (1, 2)]
    for out in outs:
        run = subprocess.run([sys.executable, str(EXTRACT), "--out", str(out)], capture_output=True, text=True)
        assert run.returncode == 0, run.stderr
    assert outs[0].read_bytes() == outs[1].read_bytes(), "extract.py is not deterministic"
    assert outs[0].read_bytes() == committed, "generated/sgai-abox.nt differs from a fresh extraction"

print(f"PASS ontology extractor parses {len(files)} Compose files incl. block scalars; abox matches a fresh run (static)")
