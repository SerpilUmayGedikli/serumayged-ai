"""Offline Phase 21.24 static regression tests for the SGAI-MON01 logging pipeline (Alloy -> Loki <- Grafana).

Scope of the checks (read from the real files):
- monitoring/config/alloy/config.alloy   : Alloy configuration (not YAML; checked by a bounded block parser)
- monitoring/provisioning/datasources/loki.yml : Grafana Loki datasource provisioning
- docker/compose/monitoring/docker-compose.yml : services, networks, ports, healthchecks, dependencies
- operations/phase-21/service-registry.json    : SGAI-MON01 logging entry

Parser limits: the Alloy file is read with a line-based parser that strips `//` comments and only recognises top-level
blocks of the form `name [\"label\"] {` ... `}` at brace depth 0 and the exact attribute lines the design uses. It does not
evaluate Alloy expressions. Negative cases run on in-memory copies; no repository file is written.

Static only: no Docker daemon, image, container or network is used. This proves the configuration is internally
consistent with the design; it does NOT prove that Alloy ships logs, that Grafana reads Loki, or that ports are reachable.
"""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
ALLOY_FILE = "monitoring/config/alloy/config.alloy"
DS_FILE = "monitoring/provisioning/datasources/loki.yml"
MON_FILE = "docker/compose/monitoring/docker-compose.yml"
REGISTRY_FILE = "operations/phase-21/service-registry.json"
PUSH_URL = "http://loki:3100/loki/api/v1/push"
ALLOY_IMAGE = re.compile(r"grafana/alloy:v\d+\.\d+\.\d+")
FORBIDDEN_ALLOY = ("discovery.docker", "loki.source.docker", "docker.sock", "/var/log", "local.file_match", "loki.source.file")


class UniqueKeyLoader(yaml.SafeLoader):
    """SafeLoader that rejects a repeated mapping key."""


def _construct_mapping(loader, node, deep=False):
    seen = set()
    for key_node, _value in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in seen:
            raise yaml.constructor.ConstructorError(None, None, f"duplicate key {key!r}", key_node.start_mark)
        seen.add(key)
    return loader.construct_mapping(node, deep=deep)


UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping)


def load_unique(text: str):
    return yaml.load(text, Loader=UniqueKeyLoader)  # noqa: S506 - SafeLoader subclass


def strip_comments(text: str) -> str:
    # `//` starts a comment only at the start of a line or after whitespace (never inside "http://...")
    return "\n".join(re.sub(r"(^|\s)//.*$", "", line) for line in text.splitlines())


def alloy_blocks(text: str) -> dict[str, str]:
    """Top-level Alloy blocks by header, e.g. 'logging' or 'loki.write \"sgai_loki\"'. Raises on unbalanced braces."""
    blocks: dict[str, str] = {}
    depth = 0
    header = None
    body: list[str] = []
    for line in strip_comments(text).splitlines():
        if depth == 0:
            m = re.match(r'^\s*([a-z_]+(?:\.[a-z_]+)*(?:\s+"[^"]+")?)\s*\{\s*$', line)
            if m:
                header, body, depth = m.group(1), [], 1
            continue
        depth += line.count("{") - line.count("}")
        if depth == 0:
            blocks[header] = "\n".join(body)
            header = None
        else:
            body.append(line)
    if depth != 0:
        raise ValueError("unbalanced braces in Alloy configuration")
    return blocks


def alloy_errors(text: str) -> list[str]:
    errors: list[str] = []
    try:
        blocks = alloy_blocks(text)
    except ValueError as exc:
        return [str(exc)]
    code = strip_comments(text)
    for token in FORBIDDEN_ALLOY:
        if token in code:
            errors.append(f"Alloy configuration must not use {token!r} (no container discovery, no host logs, no file source in Phase 21.24)")
    if "logging" not in blocks:
        errors.append("Alloy: a top-level logging block is required (self-logs)")
    elif not re.search(r"write_to\s*=\s*\[\s*loki\.write\.sgai_loki\.receiver\s*\]", blocks["logging"]):
        errors.append("Alloy: logging.write_to must reference loki.write.sgai_loki.receiver")
    if 'loki.write "sgai_loki"' not in blocks:
        errors.append('Alloy: loki.write "sgai_loki" block is required')
    else:
        wb = blocks['loki.write "sgai_loki"']
        if f'url = "{PUSH_URL}"' not in wb:
            errors.append(f"Alloy: loki.write endpoint url must be {PUSH_URL}")
        if 'job  = "sgai_alloy"' not in wb and not re.search(r'job\s*=\s*"sgai_alloy"', wb):
            errors.append('Alloy: external_labels must set job="sgai_alloy"')
        if not re.search(r'host\s*=\s*"SGAI-MON01"', wb):
            errors.append('Alloy: external_labels must set host="SGAI-MON01"')
    return errors


def compose_errors(compose: dict) -> list[str]:
    errors: list[str] = []
    svcs = compose.get("services", {})
    nets = compose.get("networks", {})
    for name in ("loki", "alloy", "grafana"):
        if name not in svcs:
            errors.append(f"service {name!r} missing")
    if errors:
        return errors
    alloy, graf, loki = svcs["alloy"], svcs["grafana"], svcs["loki"]
    if not ALLOY_IMAGE.fullmatch(str(alloy.get("image", ""))):
        errors.append(f"alloy image must be pinned grafana/alloy:vX.Y.Z (no latest), found {alloy.get('image')!r}")
    if str(alloy.get("user")) != "473:473":
        errors.append(f"alloy must run as the image's non-root uid 473, found {alloy.get('user')!r}")
    if alloy.get("networks") != ["sgai_mon_net"]:
        errors.append(f"alloy must be on sgai_mon_net only, found {alloy.get('networks')!r}")
    if "ports" in alloy or "expose" in alloy:
        errors.append("alloy must publish no ports (UI 12345 stays inside the container)")
    for vol in alloy.get("volumes", []):
        if "docker.sock" in str(vol) or str(vol).startswith("/var/log") or "/var/log:" in str(vol):
            errors.append(f"alloy must not mount docker.sock or host log directories: {vol}")
        if str(vol).startswith(".") and not str(vol).endswith(":ro"):
            errors.append(f"alloy config mount must be read-only: {vol}")
    if "cap_drop" not in alloy or "ALL" not in alloy["cap_drop"]:
        errors.append("alloy must drop all capabilities")
    limit = alloy.get("deploy", {}).get("resources", {}).get("limits", {}).get("memory")
    if limit not in ("256M", "268435456"):
        errors.append(f"alloy memory limit must be 256M (<= 256 MiB), found {limit!r}")
    if loki.get("networks") != ["sgai_mon_net"] or "ports" in loki:
        errors.append("loki must stay on sgai_mon_net only, with no published ports")
    hc = loki.get("healthcheck", {})
    if not hc or "127.0.0.1:3100/ready" not in " ".join(map(str, hc.get("test", []))):
        errors.append("loki healthcheck must probe http://127.0.0.1:3100/ready")
    if str(hc.get("start_period", "")).rstrip("s") == "" or int(str(hc.get("start_period", "0")).rstrip("s")) < 240:
        errors.append(f"loki healthcheck start_period must be at least 240s, found {hc.get('start_period')!r}")
    dep_alloy = alloy.get("depends_on", {}).get("loki", {})
    if dep_alloy.get("condition") != "service_healthy":
        errors.append("alloy must wait for loki with condition service_healthy")
    dep_graf = graf.get("depends_on", {}).get("loki", {})
    if dep_graf.get("condition") != "service_healthy" or dep_graf.get("required") is not False:
        errors.append("grafana must depend on loki (service_healthy, required: false) so profile minimal alone still starts")
    if graf.get("ports") != ["127.0.0.1:3000:3000"]:
        errors.append(f"grafana must publish only 127.0.0.1:3000:3000, found {graf.get('ports')!r}")
    if sorted(graf.get("networks", [])) != ["sgai_mon_edge", "sgai_mon_net"]:
        errors.append(f"grafana must be on sgai_mon_net and sgai_mon_edge, found {graf.get('networks')!r}")
    for name, svc in svcs.items():
        if name != "grafana" and "sgai_mon_edge" in svc.get("networks", []):
            errors.append(f"only grafana may join sgai_mon_edge; {name} does")
        if "ports" in svc and name != "grafana":
            errors.append(f"{name} must not publish ports")
    if nets.get("sgai_mon_net", {}).get("internal") is not True:
        errors.append("sgai_mon_net must stay internal: true")
    if nets.get("sgai_mon_edge", {}).get("internal") is True:
        errors.append("sgai_mon_edge must not be internal (it is the host-facing edge)")
    if "sgai_alloy_data" not in compose.get("volumes", {}):
        errors.append("sgai_alloy_data volume must be declared")
    return errors


def datasource_errors(doc: dict) -> list[str]:
    errors: list[str] = []
    if doc.get("apiVersion") != 1:
        errors.append("datasource apiVersion must be 1")
    items = doc.get("datasources", [])
    loki = [d for d in items if d.get("name") == "Loki"]
    if len(loki) != 1:
        return errors + [f"exactly one datasource named Loki required, found {len(loki)}"]
    ds = loki[0]
    if ds.get("type") != "loki":
        errors.append(f"Loki datasource type must be 'loki', found {ds.get('type')!r}")
    if ds.get("url") != "http://loki:3100":
        errors.append(f"Loki datasource url must be http://loki:3100, found {ds.get('url')!r}")
    if ds.get("uid") != "sgai-loki":
        errors.append(f"Loki datasource uid must be 'sgai-loki', found {ds.get('uid')!r}")
    if ds.get("isDefault") is True:
        errors.append("Loki must not be the default datasource (Prometheus stays default)")
    for secret in ("basicAuthPassword", "secureJsonData", "password"):
        if secret in ds:
            errors.append(f"Loki datasource must not store credentials ({secret})")
    return errors


def registry_errors(reg: dict) -> list[str]:
    entry = [s for s in reg.get("services", []) if s.get("id") == "sgai-monitoring-logging"]
    if len(entry) != 1:
        return ["registry must hold exactly one sgai-monitoring-logging entry"]
    e = entry[0]
    errors = []
    if e.get("logical_server") != "SGAI-MON01":
        errors.append("registry logging entry must name SGAI-MON01")
    if e.get("approval_required") is not True:
        errors.append("registry logging entry must require approval")
    if "fitlog" in str(e).lower() or "supabase" in str(e).lower():
        errors.append("registry logging entry must not reference fitlog or Supabase")
    return errors


# ---------------------------------------------------------------------------------------------------------
# 1. The real files pass every rule.
# ---------------------------------------------------------------------------------------------------------
alloy_text = (ROOT / ALLOY_FILE).read_text(encoding="utf-8")
ds_text = (ROOT / DS_FILE).read_text(encoding="utf-8")
compose_text = (ROOT / MON_FILE).read_text(encoding="utf-8")
COMPOSE = load_unique(compose_text)
DS = load_unique(ds_text)
REG = json.loads((ROOT / REGISTRY_FILE).read_text(encoding="utf-8"))
real = alloy_errors(alloy_text) + compose_errors(COMPOSE) + datasource_errors(DS) + registry_errors(REG)
assert not real, "logging pipeline violates the design:\n- " + "\n- ".join(real)

# ---------------------------------------------------------------------------------------------------------
# 2. Negative regression cases (in-memory copies only).
# ---------------------------------------------------------------------------------------------------------
def mut_compose(fn):
    c = copy.deepcopy(COMPOSE)
    fn(c)
    return compose_errors(c)


def mut_alloy(old, new):
    assert old in alloy_text, old
    return alloy_errors(alloy_text.replace(old, new, 1))


def mut_ds(fn):
    d = copy.deepcopy(DS)
    fn(d)
    return datasource_errors(d)


COMPOSE_CASES = {
    "alloy image latest": (lambda c: c["services"]["alloy"].update(image="grafana/alloy:latest"), "pinned"),
    "alloy image untagged": (lambda c: c["services"]["alloy"].update(image="grafana/alloy"), "pinned"),
    "alloy ports added": (lambda c: c["services"]["alloy"].update(ports=["127.0.0.1:12345:12345"]), "publish no ports"),
    "alloy docker socket": (lambda c: c["services"]["alloy"]["volumes"].append("/var/run/docker.sock:/var/run/docker.sock:ro"), "docker.sock"),
    "alloy host log mount": (lambda c: c["services"]["alloy"]["volumes"].append("/var/log:/host/log:ro"), "host log"),
    "alloy on edge network": (lambda c: c["services"]["alloy"].update(networks=["sgai_mon_net", "sgai_mon_edge"]), "alloy must be on sgai_mon_net only"),
    "alloy runs as root": (lambda c: c["services"]["alloy"].update(user="0:0"), "uid 473"),
    "alloy config mount writable": (lambda c: c["services"]["alloy"]["volumes"].__setitem__(0, c["services"]["alloy"]["volumes"][0].replace(":ro", "")), "read-only"),
    "alloy memory 512M": (lambda c: c["services"]["alloy"]["deploy"]["resources"]["limits"].update(memory="512M"), "256M"),
    "grafana 0.0.0.0 bind": (lambda c: c["services"]["grafana"].update(ports=["0.0.0.0:3000:3000"]), "127.0.0.1:3000:3000"),
    "grafana all-interfaces bind": (lambda c: c["services"]["grafana"].update(ports=["3000:3000"]), "127.0.0.1:3000:3000"),
    "grafana not on edge": (lambda c: c["services"]["grafana"].update(networks=["sgai_mon_net"]), "sgai_mon_edge"),
    "prometheus on edge": (lambda c: c["services"]["prometheus"].update(networks=["sgai_mon_net", "sgai_mon_edge"]), "only grafana"),
    "mon_net not internal": (lambda c: c["networks"]["sgai_mon_net"].update(internal=False), "internal: true"),
    "edge network internal": (lambda c: c["networks"]["sgai_mon_edge"].update(internal=True), "must not be internal"),
    "loki port published": (lambda c: c["services"]["loki"].update(ports=["127.0.0.1:3100:3100"]), "no published ports"),
    "loki healthcheck removed": (lambda c: c["services"]["loki"].pop("healthcheck"), "127.0.0.1:3100/ready"),
    "loki start_period 60s": (lambda c: c["services"]["loki"]["healthcheck"].update(start_period="60s"), "240s"),
    "alloy not waiting for loki": (lambda c: c["services"]["alloy"].pop("depends_on"), "service_healthy"),
    "grafana required loki": (lambda c: c["services"]["grafana"]["depends_on"]["loki"].pop("required"), "required: false"),
    "alloy registry removed from compose": (lambda c: c["services"].pop("alloy"), "missing"),
}
for name, (fn, needle) in COMPOSE_CASES.items():
    errs = mut_compose(fn)
    assert errs, f"negative compose case not detected: {name}"
    assert any(needle in e for e in errs), f"negative compose case {name}: no message mentions {needle!r}: {errs}"

ALLOY_CASES = {
    "discovery.docker added": (f'loki.write "sgai_loki" {{', 'discovery.docker "all" {}\nloki.write "sgai_loki" {{', "discovery.docker"),
    "loki.source.docker added": (f'loki.write "sgai_loki" {{', 'loki.source.docker "all" {}\nloki.write "sgai_loki" {{', "loki.source.docker"),
    "push url changed": (PUSH_URL, "http://loki.example.invalid:3100/loki/api/v1/push", "endpoint url"),
    "write_to removed": ("write_to = [loki.write.sgai_loki.receiver]", "write_to = []", "logging.write_to"),
    "job label changed": ('job  = "sgai_alloy"', 'job  = "other"', "job=\"sgai_alloy\""),
    "host label removed": ('host = "SGAI-MON01"', 'host = "X"', "host=\"SGAI-MON01\""),
    "unbalanced braces": ("external_labels = {", "external_labels = {{", "unbalanced"),
}
for name, (old, new, needle) in ALLOY_CASES.items():
    errs = mut_alloy(old, new)
    assert errs, f"negative Alloy case not detected: {name}"
    assert any(needle in e for e in errs), f"negative Alloy case {name}: no message mentions {needle!r}: {errs}"
# file-source line must stay commented out
assert alloy_errors(alloy_text.replace("// A future file source", "loki.source.file \"x\" {}\n// A future file source", 1))

DS_CASES = {
    "url changed": (lambda d: d["datasources"][0].update(url="http://localhost:3100"), "url"),
    "uid removed": (lambda d: d["datasources"][0].pop("uid"), "uid"),
    "type changed": (lambda d: d["datasources"][0].update(type="prometheus"), "type"),
    "made default": (lambda d: d["datasources"][0].update(isDefault=True), "default"),
    "password stored": (lambda d: d["datasources"][0].update(basicAuthPassword="x"), "credentials"),
    "datasource renamed": (lambda d: d["datasources"][0].update(name="Logs"), "exactly one datasource named Loki"),
}
for name, (fn, needle) in DS_CASES.items():
    errs = mut_ds(fn)
    assert errs, f"negative datasource case not detected: {name}"
    assert any(needle in e for e in errs), f"negative datasource case {name}: no message mentions {needle!r}: {errs}"

# duplicate keys are rejected by the loader used for the real compose file
try:
    load_unique(compose_text + "\nservices: {}\n")  # second top-level 'services' key
except yaml.YAMLError as exc:
    assert "duplicate key" in str(exc)
else:
    raise AssertionError("loader accepted a duplicated Compose service key")

# registry negative cases
reg_bad = copy.deepcopy(REG)
reg_bad["services"] = [s for s in reg_bad["services"] if s["id"] != "sgai-monitoring-logging"]
assert registry_errors(reg_bad) and "exactly one" in registry_errors(reg_bad)[0]

# no repository file was written by this test
assert (ROOT / ALLOY_FILE).read_text(encoding="utf-8") == alloy_text and (ROOT / MON_FILE).read_text(encoding="utf-8") == compose_text
print(f"PASS Phase 21.24 logging pipeline static checks ({len(COMPOSE_CASES) + len(ALLOY_CASES) + len(DS_CASES) + 2} negative cases; Alloy, Loki and Grafana not run)")
