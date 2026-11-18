"""Phase 21.27 infrastructure ontology checks (offline, static). Writes nothing to the repository.

Needs rdflib and pyshacl. Without them the test prints a SKIP line and exits 0.
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    import pyshacl  # noqa: F401
    import rdflib  # noqa: F401
except ImportError:
    print("SKIP Phase 21.27 ontology tests (rdflib/pyshacl not installed)")
    sys.exit(0)

from rdflib import Graph, Literal, URIRef
from rdflib.namespace import RDF, SH, XSD

ROOT = Path(__file__).resolve().parents[2]
ONT = ROOT / "architecture" / "ontology"
NS = "https://ontology.serumayged.test/sgai#"
SGAI = lambda local: URIRef(NS + local)  # noqa: E731


def load_module(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ONT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


validate = load_module("sgai_validate", "agents/validate.py")
query = load_module("sgai_query", "agents/query.py")

ABOX = ONT / "generated" / "sgai-abox.nt"
BASELINE = ONT / "known-findings.json"
QUERIES = sorted((ONT / "queries").glob("*.rq"))

# ---------------------------------------------------------------- 1. deterministic extraction
committed = ABOX.read_bytes()
with tempfile.TemporaryDirectory() as tmp:
    first, second = Path(tmp) / "run1.nt", Path(tmp) / "run2.nt"
    for target in (first, second):
        run = subprocess.run(
            [sys.executable, str(ONT / "agents" / "extract.py"), "--out", str(target)],
            capture_output=True, text=True,
        )
        assert run.returncode == 0, run.stderr
    assert first.read_bytes() == second.read_bytes(), "extract.py is not deterministic"
    assert first.read_bytes() == committed, "generated/sgai-abox.nt differs from a fresh extraction"
print("PASS extract.py is deterministic and matches generated/sgai-abox.nt")

# ---------------------------------------------------------------- 2. baseline validation exit code
run = subprocess.run(
    [sys.executable, str(ONT / "agents" / "validate.py"), "--baseline", str(BASELINE)],
    capture_output=True, text=True,
)
assert run.returncode == 0, run.stdout + run.stderr
assert "BASELINE MATCH" in run.stdout, run.stdout
print("PASS validate.py --baseline known-findings.json exits 0 (violation set equals baseline)")

# ---------------------------------------------------------------- 3. six competency queries run without error
assert len(QUERIES) == 6, [p.name for p in QUERIES]
for path in QUERIES:
    names, rows = query.run(path)
    assert names, f"{path.name} returned no variables"
print(f"PASS {len(QUERIES)} competency queries run without error")

# ---------------------------------------------------------------- 4. Phase 21.24 design invariants
graph = Graph()
graph.parse(ONT / "sgai-core.ttl", format="turtle")
graph.parse(ABOX, format="nt")

assert not list(graph.triples((SGAI("service/monitoring/loki"), SGAI("hasPortBinding"), None))), "loki must publish no host port"

grafana_ports = []
for port in graph.objects(SGAI("service/monitoring/grafana"), SGAI("hasPortBinding")):
    grafana_ports.append((str(graph.value(port, SGAI("hostIp"))), str(graph.value(port, SGAI("hostPort")))))
assert grafana_ports == [("127.0.0.1", "3000")], grafana_ports

assert str(graph.value(SGAI("network/sgai_mon_net"), SGAI("isInternal"))) == "true"
assert str(graph.value(SGAI("image/grafana/alloy:v1.22.0"), SGAI("imageTag"))) == "v1.22.0"
print("PASS Phase 21.24 invariants: loki no host port, grafana 127.0.0.1:3000, sgai_mon_net internal, alloy v1.22.0")

# ---------------------------------------------------------------- 5. shapes file contains exactly six node shapes
shapes = validate.load_shapes()
node_shapes = set(shapes.subjects(RDF.type, SH.NodeShape))
assert len(node_shapes) == 6, sorted(str(s) for s in node_shapes)
print("PASS shapes file defines exactly six node shapes")

# ---------------------------------------------------------------- 6. negative scenarios (in memory only)
baseline = validate.load_baseline(BASELINE)
assert validate.violations(validate.load_data(ABOX), shapes) == baseline, "baseline is not the current violation set"


def expect_new_violation(label: str, mutate, focus: str, shape: str) -> None:
    data = validate.load_data(ABOX)
    mutate(data)
    found = validate.violations(data, shapes)
    new = found - baseline
    assert (focus, shape) in new, f"{label}: expected new ({focus}, {shape}); new pairs were {sorted(new)}"
    print(f"PASS negative: {label} -> {shape}")


def drop_hosted_on_loki(g: Graph) -> None:
    g.remove((SGAI("service/monitoring/loki"), SGAI("hostedOn"), None))


def add_zero_zero_port(g: Graph) -> None:
    port = SGAI("port/loki/1")
    g.add((SGAI("service/monitoring/loki"), SGAI("hasPortBinding"), port))
    g.add((port, RDF.type, SGAI("PortBinding")))
    g.add((port, SGAI("hostIp"), Literal("0.0.0.0", datatype=XSD.string)))


def set_latest_tag(g: Graph) -> None:
    image = SGAI("image/grafana/grafana:11.5.2")
    g.remove((image, SGAI("imageTag"), None))
    g.add((image, SGAI("imageTag"), Literal("latest", datatype=XSD.string)))


def set_accepted_status(g: Graph) -> None:
    adr = SGAI("adr/ADR-P21-001")
    g.remove((adr, SGAI("adrStatus"), None))
    g.add((adr, SGAI("adrStatus"), Literal("ACCEPTED", datatype=XSD.string)))


def lowercase_server_id(g: Graph) -> None:
    server = SGAI("server/SGAI-MON01")
    g.remove((server, SGAI("serverId"), None))
    g.add((server, SGAI("serverId"), Literal("sgai-mon01", datatype=XSD.string)))


expect_new_violation("loki without hostedOn", drop_hosted_on_loki, "sgai:service/monitoring/loki", "ServiceShape")
expect_new_violation("loki published on 0.0.0.0", add_zero_zero_port, "sgai:port/loki/1", "PortBindingShape")
expect_new_violation("grafana image tag latest", set_latest_tag, "sgai:image/grafana/grafana:11.5.2", "ImageShape")
expect_new_violation("ADR status ACCEPTED", set_accepted_status, "sgai:adr/ADR-P21-001", "AdrShape")
expect_new_violation("lowercase server id", lowercase_server_id, "sgai:server/SGAI-MON01", "LogicalServerShape")

print("PASS Phase 21.27 ontology tests")
