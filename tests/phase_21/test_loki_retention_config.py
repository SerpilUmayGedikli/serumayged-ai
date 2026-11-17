"""Offline Phase 21.18 regression tests for the Loki retention configuration added in Phase 21.17.

Static only: reads the real `monitoring/config/loki.yml` and `docker/compose/monitoring/docker-compose.yml` and checks
them against facts taken from the Loki v3.4.2 source (see docs/operations/phase-21.7-db-monitoring-configuration.md).
Negative cases run on in-memory deep copies; no repository file is written. No Docker daemon, Loki binary, image or
network is used, so this proves that the configuration is consistent - it does NOT prove that Loki starts, that the
compactor runs, or that data is actually deleted after 24h (`loki -verify-config` and runtime checks are NOT_RUN).

Not verifiable here: the image's uid 10001 and its ownership of /loki come from the v3.4.2 Dockerfile, not from a
pulled image; this test only checks that Compose does not override the user and keeps /loki on the named volume.
"""
from __future__ import annotations

import copy
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
LOKI_FILE = "monitoring/config/loki.yml"
MON_FILE = "docker/compose/monitoring/docker-compose.yml"
LOKI_IMAGE = "grafana/loki:3.4.2"
DATA_ROOT = "/loki"

# Key names are the yaml tags of Loki v3.4.2 (pkg/compactor/compactor.go, pkg/loki/common/common.go).
EXPECTED_COMPACTOR = {
    "working_directory": "/loki/compactor",
    "compaction_interval": "10m",
    "retention_enabled": True,
    "retention_delete_delay": "2h",
    "delete_request_store": "filesystem",
}
EXPECTED_SCHEMA = [{"from": "2025-01-01", "store": "tsdb", "object_store": "filesystem", "schema": "v13",
                    "index": {"prefix": "index_", "period": "24h"}}]
EXPECTED_TOP_LEVEL = {"auth_enabled", "server", "common", "schema_config", "compactor", "limits_config"}
COMPACTOR_ONLY_KEYS = set(EXPECTED_COMPACTOR)


class UniqueKeyLoader(yaml.SafeLoader):
    """SafeLoader that fails on a repeated mapping key instead of silently keeping the last value."""


def _construct_mapping(loader: yaml.SafeLoader, node: yaml.MappingNode, deep: bool = False):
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


def is_under_data_root(path) -> bool:
    return isinstance(path, str) and (path == DATA_ROOT or path.startswith(DATA_ROOT + "/")) and ".." not in path


def loki_errors(cfg) -> list[str]:
    """Return one message per violated rule (empty list = configuration is as required)."""
    errors: list[str] = []
    if not isinstance(cfg, dict):
        return ["loki.yml: top level is not a mapping"]
    if set(cfg) != EXPECTED_TOP_LEVEL:
        errors.append(f"top-level keys must be {sorted(EXPECTED_TOP_LEVEL)}, found {sorted(cfg)}")

    # A. retention
    limits = cfg.get("limits_config")
    period = limits.get("retention_period") if isinstance(limits, dict) else None
    if period != "24h":
        errors.append(f"limits_config.retention_period must be the string '24h', found {period!r}")
    comp = cfg.get("compactor")
    if not isinstance(comp, dict):
        errors.append("compactor block missing: retention is only applied by the compactor")
        comp = {}
    if set(comp) != set(EXPECTED_COMPACTOR):
        errors.append(f"compactor keys must be {sorted(EXPECTED_COMPACTOR)}, found {sorted(comp)}")
    for key, want in EXPECTED_COMPACTOR.items():
        got = comp.get(key)
        if type(got) is not type(want) or got != want:
            errors.append(f"compactor.{key} must be {want!r} ({type(want).__name__}), found {got!r} ({type(got).__name__})")
    wd = comp.get("working_directory")
    if not (isinstance(wd, str) and wd.strip()):
        errors.append("compactor.working_directory must be a non-empty string")
    # wrong level: compactor settings placed outside the compactor block are ignored by Loki
    for section in ("limits_config", "common"):
        block = cfg.get(section) if isinstance(cfg.get(section), dict) else {}
        misplaced = COMPACTOR_ONLY_KEYS & set(block)
        if misplaced:
            errors.append(f"{sorted(misplaced)} defined under {section}; Loki reads them only from compactor")
    misplaced_top = (COMPACTOR_ONLY_KEYS | {"retention_period"}) & set(cfg)
    if misplaced_top:
        errors.append(f"{sorted(misplaced_top)} defined at top level instead of compactor/limits_config")

    # B. filesystem storage and schema
    common = cfg.get("common") if isinstance(cfg.get("common"), dict) else {}
    fs = common.get("storage", {}).get("filesystem") if isinstance(common.get("storage"), dict) else None
    fs = fs if isinstance(fs, dict) else {}
    for key in ("chunks_directory", "rules_directory"):
        value = fs.get(key)
        if not (isinstance(value, str) and value.strip()):
            errors.append(f"common.storage.filesystem.{key} must be a non-empty string, found {value!r}")
    if set(fs) - {"chunks_directory", "rules_directory"}:
        errors.append(f"unexpected keys in common.storage.filesystem: {sorted(set(fs) - {'chunks_directory', 'rules_directory'})}")
    if common.get("path_prefix") != DATA_ROOT:
        errors.append(f"common.path_prefix must be {DATA_ROOT!r} (derived defaults for compactor/tsdb), found {common.get('path_prefix')!r}")
    for label, path in (("common.path_prefix", common.get("path_prefix")), ("compactor.working_directory", wd),
                        ("chunks_directory", fs.get("chunks_directory")), ("rules_directory", fs.get("rules_directory"))):
        if not is_under_data_root(path):
            errors.append(f"{label} must be under {DATA_ROOT} (the persistent volume), found {path!r}")
    schema = cfg.get("schema_config", {}).get("configs") if isinstance(cfg.get("schema_config"), dict) else None
    if schema != EXPECTED_SCHEMA:
        errors.append(f"schema_config.configs changed: expected {EXPECTED_SCHEMA}, found {schema!r}")
    if isinstance(schema, list):
        for i, entry in enumerate(schema):
            p = entry.get("index", {}).get("period") if isinstance(entry, dict) else None
            if p != "24h":
                errors.append(f"schema_config.configs[{i}].index.period must be '24h' (retention requirement), found {p!r}")
            store = entry.get("object_store") if isinstance(entry, dict) else None
            if store != comp.get("delete_request_store"):
                errors.append(f"compactor.delete_request_store {comp.get('delete_request_store')!r} must equal schema object_store {store!r}")

    # D. other settings kept as designed
    if cfg.get("auth_enabled") is not False:
        errors.append(f"auth_enabled must be boolean false, found {cfg.get('auth_enabled')!r}")
    if cfg.get("server") != {"http_listen_port": 3100}:
        errors.append(f"server must be {{'http_listen_port': 3100}}, found {cfg.get('server')!r}")
    rf = common.get("replication_factor")
    if type(rf) is not int or rf != 1:
        errors.append(f"common.replication_factor must be integer 1, found {rf!r}")
    if common.get("ring") != {"kvstore": {"store": "inmemory"}}:
        errors.append(f"common.ring must be in-memory kvstore, found {common.get('ring')!r}")
    return errors


def loki_paths(cfg) -> list[str]:
    common = cfg.get("common", {})
    fs = common.get("storage", {}).get("filesystem", {})
    return [p for p in (common.get("path_prefix"), cfg.get("compactor", {}).get("working_directory"),
                        fs.get("chunks_directory"), fs.get("rules_directory")) if p]


def compose_errors(compose, cfg) -> list[str]:
    """C. the Loki data paths must live on a declared named volume mounted at /loki."""
    errors: list[str] = []
    svc = compose.get("services", {}).get("loki")
    if not isinstance(svc, dict):
        return ["Compose service 'loki' missing"]
    if svc.get("image") != LOKI_IMAGE:
        errors.append(f"loki image must be {LOKI_IMAGE} (config keys were checked for this version), found {svc.get('image')!r}")
    data_mounts = [v for v in svc.get("volumes", []) if isinstance(v, str) and not v.startswith(".") and v.split(":")[1:2] == [DATA_ROOT]]
    if len(data_mounts) != 1:
        errors.append(f"exactly one named volume must be mounted at {DATA_ROOT}, found {data_mounts}")
    else:
        name = data_mounts[0].split(":")[0]
        declared = compose.get("volumes", {}) or {}
        if name not in declared:
            errors.append(f"volume {name!r} mounted at {DATA_ROOT} is not declared under top-level volumes")
        elif (declared[name] or {}).get("name") != name:
            errors.append(f"volume {name!r} must keep its explicit name, found {(declared[name] or {}).get('name')!r}")
        if name != "sgai_loki_data":
            errors.append(f"Loki data volume must be 'sgai_loki_data', found {name!r}")
    for path in loki_paths(cfg):
        if not is_under_data_root(path):
            errors.append(f"Loki path {path!r} is not on the {DATA_ROOT} volume")
    # image user (uid 10001, owner of /loki in the v3.4.2 Dockerfile) must not be overridden; /loki must stay writable
    if "user" in svc:
        errors.append(f"Compose overrides the Loki image user ({svc['user']!r}); /loki ownership is only known for uid 10001")
    if svc.get("read_only") or any(str(t).split(":")[0] == DATA_ROOT for t in svc.get("tmpfs", []) or []):
        errors.append(f"{DATA_ROOT} must stay a writable persistent volume (no read_only, no tmpfs over it)")
    if svc.get("command") != ["-config.file=/etc/loki/config.yml"]:
        errors.append(f"Loki must read the mounted config, found command {svc.get('command')!r}")
    return errors


# ---------------------------------------------------------------------------------------------------------
# 1. The real repository files pass every rule.
# ---------------------------------------------------------------------------------------------------------
loki_text = (ROOT / LOKI_FILE).read_text(encoding="utf-8")
mon_text = (ROOT / MON_FILE).read_text(encoding="utf-8")
LOKI = load_unique(loki_text)           # fails on invalid YAML or a duplicated key
COMPOSE = load_unique(mon_text)
assert LOKI == yaml.safe_load(loki_text), "duplicate-key loader and safe_load disagree"
real = loki_errors(LOKI) + compose_errors(COMPOSE, LOKI)
assert not real, "loki.yml / Compose violate the retention rules:\n- " + "\n- ".join(real)

# ---------------------------------------------------------------------------------------------------------
# 2. Negative regression cases (deep copies only; the files above are never written).
# ---------------------------------------------------------------------------------------------------------
def mutated(fn, base=LOKI):
    cfg = copy.deepcopy(base)
    fn(cfg)
    return cfg


LOKI_CASES = {
    "retention_enabled false": (lambda c: c["compactor"].update(retention_enabled=False), "compactor.retention_enabled"),
    "retention_enabled as string": (lambda c: c["compactor"].update(retention_enabled="true"), "compactor.retention_enabled"),
    "retention_period removed": (lambda c: c["limits_config"].pop("retention_period"), "limits_config.retention_period"),
    "retention_period 48h": (lambda c: c["limits_config"].update(retention_period="48h"), "limits_config.retention_period"),
    "delete_request_store removed": (lambda c: c["compactor"].pop("delete_request_store"), "compactor.delete_request_store"),
    "delete_request_store changed": (lambda c: c["compactor"].update(delete_request_store="s3"), "compactor.delete_request_store"),
    "working_directory removed": (lambda c: c["compactor"].pop("working_directory"), "compactor.working_directory"),
    "working_directory empty": (lambda c: c["compactor"].update(working_directory=""), "compactor.working_directory"),
    "working_directory off volume": (lambda c: c["compactor"].update(working_directory="/tmp/compactor"), "/loki"),
    "compaction_interval changed": (lambda c: c["compactor"].update(compaction_interval="1h"), "compactor.compaction_interval"),
    "retention_delete_delay changed": (lambda c: c["compactor"].update(retention_delete_delay="0s"), "compactor.retention_delete_delay"),
    "compactor block removed": (lambda c: c.pop("compactor"), "compactor"),
    "chunks_directory removed": (lambda c: c["common"]["storage"]["filesystem"].pop("chunks_directory"), "chunks_directory"),
    "rules_directory removed": (lambda c: c["common"]["storage"]["filesystem"].pop("rules_directory"), "rules_directory"),
    "chunks_directory off volume": (lambda c: c["common"]["storage"]["filesystem"].update(chunks_directory="/var/chunks"), "/loki"),
    "schema period 168h": (lambda c: c["schema_config"]["configs"][0]["index"].update(period="168h"), "index.period"),
    "schema object_store changed": (lambda c: c["schema_config"]["configs"][0].update(object_store="s3"), "object_store"),
    "retention_enabled at wrong level": (lambda c: (c["compactor"].pop("retention_enabled"), c["limits_config"].update(retention_enabled=True)), "under limits_config"),
    "retention_period at top level": (lambda c: c.update(retention_period=c["limits_config"].pop("retention_period")), "top level"),
    "auth_enabled true": (lambda c: c.update(auth_enabled=True), "auth_enabled"),
    "replication_factor string": (lambda c: c["common"].update(replication_factor="1"), "replication_factor"),
    "ring changed": (lambda c: c["common"].update(ring={"kvstore": {"store": "consul"}}), "common.ring"),
    "server port changed": (lambda c: c["server"].update(http_listen_port=3101), "server"),
}
for name, (fn, needle) in LOKI_CASES.items():
    errs = loki_errors(mutated(fn))
    assert errs, f"negative case not detected: {name}"
    assert any(needle in e for e in errs), f"negative case {name}: no message mentions {needle!r}: {errs}"


def mutate_compose(fn):
    c = copy.deepcopy(COMPOSE)
    fn(c["services"]["loki"], c)
    return compose_errors(c, LOKI)


def repoint(svc, target):
    svc["volumes"] = [v if not v.startswith("sgai_loki_data:") else target for v in svc["volumes"]]


COMPOSE_CASES = {
    "data volume mount removed": (lambda s, c: s.update(volumes=[v for v in s["volumes"] if not v.startswith("sgai_loki_data:")]), "exactly one named volume"),
    "data volume mounted elsewhere": (lambda s, c: repoint(s, "sgai_loki_data:/data"), "exactly one named volume"),
    "data volume renamed in mount": (lambda s, c: repoint(s, "other_loki_data:/loki"), "not declared"),
    "top-level volume removed": (lambda s, c: c["volumes"].pop("sgai_loki_data"), "not declared"),
    "volume explicit name changed": (lambda s, c: c["volumes"]["sgai_loki_data"].update(name="loki"), "explicit name"),
    "user override": (lambda s, c: s.update(user="0:0"), "overrides the Loki image user"),
    "tmpfs over /loki": (lambda s, c: s.update(tmpfs=["/loki"]), "writable persistent volume"),
    "read_only root": (lambda s, c: s.update(read_only=True), "writable persistent volume"),
    "image changed": (lambda s, c: s.update(image="grafana/loki:latest"), "loki image"),
    "config flag removed": (lambda s, c: s.pop("command"), "mounted config"),
    "loki service removed": (lambda s, c: c["services"].pop("loki"), "missing"),
}
for name, (fn, needle) in COMPOSE_CASES.items():
    errs = mutate_compose(fn)
    assert errs, f"negative Compose case not detected: {name}"
    assert any(needle in e for e in errs), f"negative Compose case {name}: no message mentions {needle!r}: {errs}"
# a config path moved off the volume is also caught by the Compose cross-check
assert any("not on the /loki volume" in e for e in compose_errors(COMPOSE, mutated(lambda c: c["compactor"].update(working_directory="/tmp/x"))))

# duplicate keys and invalid YAML are rejected by the loader used for the real file
for bad_text, needle in ((loki_text + "compactor: {retention_enabled: false}\n", "duplicate key 'compactor'"),
                         (loki_text.replace("  retention_enabled: true\n", "  retention_enabled: true\n  retention_enabled: false\n"), "duplicate key 'retention_enabled'"),
                         ("compactor: [unclosed\n", "")):
    assert bad_text != loki_text
    try:
        load_unique(bad_text)
    except yaml.YAMLError as exc:
        assert needle in str(exc), f"unexpected loader error: {exc}"
    else:
        raise AssertionError(f"loader accepted invalid YAML ({needle or 'syntax error'})")

assert (ROOT / LOKI_FILE).read_text(encoding="utf-8") == loki_text and (ROOT / MON_FILE).read_text(encoding="utf-8") == mon_text
print(f"PASS Phase 21.18 Loki retention regression checks ({len(LOKI_CASES) + len(COMPOSE_CASES) + 4} negative cases; static, Loki not run)")
