"""Phase 21.30 SGAI laboratory standard checks (static, offline). Writes nothing; reads labs/*/docker-compose.yml.

Uses PyYAML (already installed in the system Python) with a strict loader that rejects duplicate keys.
Negative cases mutate the real compose text in memory and must each produce a violation.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
LABS = ROOT / "labs"
KNOWN_SERVERS = {
    "SGAI-LNX01", "SGAI-WEB01", "SGAI-DB01", "SGAI-MON01", "SGAI-DC01", "SGAI-NET01",
    "SGAI-BKP01", "SGAI-AI01", "SGAI-MLO01", "SGAI-CLD01", "SGAI-K8S01",
}
MEM_RE = re.compile(r"^(\d+)([mg])$")


class StrictLoader(yaml.SafeLoader):
    pass


def _no_duplicates(loader, node, deep=False):
    seen = set()
    for key_node, _ in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in seen:
            raise ValueError(f"duplicate key: {key}")
        seen.add(key)
    return loader.construct_mapping_orig(node, deep)


StrictLoader.construct_mapping_orig = StrictLoader.construct_mapping
StrictLoader.construct_mapping = lambda self, node, deep=False: _no_duplicates(self, node, deep)


def _mem_mib(value: str) -> int | None:
    match = MEM_RE.match(str(value))
    if not match:
        return None
    amount, unit = int(match.group(1)), match.group(2)
    return amount if unit == "m" else amount * 1024


def check_lab(lab_id: str, text: str) -> list[str]:
    """Return a list of violation messages for one lab compose file (empty list = compliant)."""
    problems: list[str] = []
    try:
        data = yaml.load(text, Loader=StrictLoader) or {}
    except (yaml.YAMLError, ValueError) as error:
        return [f"yaml: {error}"]
    prefix = "sgai_lab_" + lab_id.replace("-", "_") + "_"

    if data.get("name") != f"sgai-lab-{lab_id}":
        problems.append(f"name must be sgai-lab-{lab_id}, got {data.get('name')!r}")

    for net_key, net in (data.get("networks") or {}).items():
        net = net or {}
        if net.get("internal") is not True:
            problems.append(f"network {net_key}: internal must be true")
        if not str(net.get("name", net_key)).startswith(prefix):
            problems.append(f"network {net_key}: name must start with {prefix}")

    for vol_key, vol in (data.get("volumes") or {}).items():
        vol = vol or {}
        if not str(vol.get("name", vol_key)).startswith(prefix):
            problems.append(f"volume {vol_key}: name must start with {prefix}")

    for svc_name, svc in (data.get("services") or {}).items():
        svc = svc or {}
        image = svc.get("image", "")
        tag = image.rsplit(":", 1)[1] if ":" in image.rsplit("/", 1)[-1] else ""
        if not tag or tag in {"latest", "stable", "edge"}:
            problems.append(f"service {svc_name}: image must have a fixed tag, got {image!r}")

        for port in svc.get("ports") or []:
            if not str(port).startswith("127.0.0.1:"):
                problems.append(f"service {svc_name}: port {port!r} must be 127.0.0.1-bound")

        for volume in svc.get("volumes") or []:
            if "docker.sock" in str(volume):
                problems.append(f"service {svc_name}: docker.sock mount is forbidden")

        for env_file in svc.get("env_file") or []:
            if not str(env_file).startswith("${SGAI_LAB_SECRET_DIR}/"):
                problems.append(f"service {svc_name}: env_file must start with ${{SGAI_LAB_SECRET_DIR}}/")

        env = svc.get("environment") or {}
        if isinstance(env, dict):
            for key, value in env.items():
                if re.search(r"(PASSWORD|SECRET|TOKEN|KEY)", str(key)) and str(value).strip() not in ("", "None"):
                    if "${" not in str(value):
                        problems.append(f"service {svc_name}: plaintext secret in environment: {key}")

        server = svc.get("x-sgai-server")
        role = svc.get("x-sgai-role")
        if (server is None) == (role is None):
            problems.append(f"service {svc_name}: exactly one of x-sgai-server or x-sgai-role is required")
        if server is not None:
            if not re.fullmatch(r"SGAI-[A-Z0-9]+", str(server)) or server not in KNOWN_SERVERS:
                problems.append(f"service {svc_name}: unknown or invalid x-sgai-server {server!r}")
        if role is not None and role != "external-client":
            problems.append(f"service {svc_name}: unknown x-sgai-role {role!r}")

        mem = _mem_mib(svc.get("mem_limit", ""))
        if mem is None or mem > 512:
            problems.append(f"service {svc_name}: mem_limit must be <= 512m, got {svc.get('mem_limit')!r}")
        try:
            cpus = float(svc.get("cpus", "nan"))
        except ValueError:
            cpus = float("nan")
        if not (cpus <= 0.5):
            problems.append(f"service {svc_name}: cpus must be <= 0.5, got {svc.get('cpus')!r}")

    return problems


def lab_directories() -> list[Path]:
    return sorted(p.parent for p in LABS.glob("*/docker-compose.yml"))


# ---------------------------------------------------------------- positive checks on every lab
labs = lab_directories()
assert labs, "no labs/*/docker-compose.yml found"
for lab_dir in labs:
    lab_id = lab_dir.name
    text = (lab_dir / "docker-compose.yml").read_text(encoding="utf-8")
    problems = check_lab(lab_id, text)
    assert not problems, f"{lab_id}: {problems}"
    assert (lab_dir / "run.ps1").exists(), f"{lab_id}: run.ps1 missing"
    assert (lab_dir / "README.md").exists(), f"{lab_id}: README.md missing"
    run_text = (lab_dir / "run.ps1").read_text(encoding="utf-8")
    for forbidden in ("docker volume rm", "prune", "docker.sock"):
        assert forbidden not in run_text, f"{lab_id}: run.ps1 contains {forbidden!r}"
print(f"PASS {len(labs)} lab(s): compose standard, README and run.ps1 presence, forbidden commands absent")

common = (LABS / "_common" / "lab-common.ps1").read_text(encoding="utf-8")
assert "'down', '-v', '--remove-orphans'" in common, "the only down -v command must be in Invoke-SgaiLabDown"
assert common.count("'down', '-v'") == 1, "down -v must appear exactly once"
print("PASS down -v appears only in Invoke-SgaiLabDown (lab-common.ps1)")

# ---------------------------------------------------------------- negative checks (in memory)
BASE = (LABS / "dc01-identity" / "docker-compose.yml").read_text(encoding="utf-8")
assert check_lab("dc01-identity", BASE) == [], "baseline compose must be compliant"

NEGATIVES = [
    ("latest tag", BASE.replace("osixia/openldap:1.5.0", "osixia/openldap:latest", 1), "fixed tag"),
    ("untagged image", BASE.replace("osixia/openldap:1.5.0", "osixia/openldap", 1), "fixed tag"),
    ("network internal false", BASE.replace("internal: true", "internal: false", 1), "internal must be true"),
    ("volume without prefix", BASE.replace("name: sgai_lab_dc01_identity_ldap_data", "name: ldap_data", 1), "must start with"),
    ("all-interfaces port", BASE.replace("    cpus: \"0.5\"\n", "    cpus: \"0.5\"\n    ports:\n      - \"0.0.0.0:389:389\"\n", 1), "127.0.0.1-bound"),
    ("port without host ip", BASE.replace("    cpus: \"0.5\"\n", "    cpus: \"0.5\"\n    ports:\n      - \"389:389\"\n", 1), "127.0.0.1-bound"),
    ("docker socket mount", BASE.replace("      - sgai_lab_dc01_identity_ldap_config:/etc/ldap/slapd.d", "      - sgai_lab_dc01_identity_ldap_config:/etc/ldap/slapd.d\n      - /var/run/docker.sock:/var/run/docker.sock", 1), "docker.sock"),
    ("plaintext password in environment", BASE.replace('      LDAP_TLS: "true"', '      LDAP_TLS: "true"\n      LDAP_ADMIN_PASSWORD: abc', 1), "plaintext secret"),
    ("missing server id", BASE.replace("    x-sgai-server: SGAI-DC01\n    mem_limit: 512m", "    mem_limit: 512m", 1), "exactly one of"),
    ("unknown server id", BASE.replace("x-sgai-server: SGAI-DC01", "x-sgai-server: SGAI-XYZ01", 1), "unknown or invalid"),
    ("server and client role together", BASE.replace("    x-sgai-server: SGAI-DC01\n    mem_limit: 512m", "    x-sgai-server: SGAI-DC01\n    x-sgai-role: external-client\n    mem_limit: 512m", 1), "exactly one of"),
    ("memory limit 2g", BASE.replace("mem_limit: 512m", "mem_limit: 2g", 1), "mem_limit"),
    ("project name mismatch", BASE.replace("name: sgai-lab-dc01-identity", "name: sgai-lab-other", 1), "name must be"),
    ("duplicate top-level key", BASE + "\nname: sgai-lab-dc01-identity\n", "duplicate key"),
    ("env_file outside secret dir", BASE.replace("${SGAI_LAB_SECRET_DIR}/ldap_admin_password.env", "./ldap_admin_password.env", 1), "env_file must start"),
]
for label, mutated, expected in NEGATIVES:
    found = check_lab("dc01-identity", mutated)
    assert found, f"negative not detected: {label}"
    assert any(expected in message for message in found), f"{label}: expected '{expected}' in {found}"
print(f"PASS {len(NEGATIVES)} negative cases detected (duplicate keys, tags, ports, sockets, secrets, server ids, limits, names, env files)")

print("PASS Phase 21.30 labs standard (static)")
