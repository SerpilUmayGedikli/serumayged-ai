"""Offline Phase 21.7 regression tests for audit findings H2 (PostgreSQL Compose) and H3 (monitoring Compose).

Static only: parses Compose/Prometheus/Grafana/Loki files and the repository's ignore rules. No Docker daemon,
container, image or network is used, so this proves that the configuration is internally consistent and follows the
documented security policy - it does NOT prove that PostgreSQL, Prometheus or Grafana start or behave correctly.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
HAS_GIT = (ROOT / ".git").exists()


def load(path: str):
    return yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))


def host_path(compose_file: str, volume: str) -> tuple[Path, str]:
    """Split `host:container[:mode]` and resolve the host side relative to the Compose file."""
    parts = volume.split(":")
    return (ROOT / compose_file).parent.joinpath(parts[0]).resolve(), parts[1]


def git_ignored(path: str) -> bool:
    return subprocess.run(["git", "check-ignore", "-q", "--", path], cwd=ROOT).returncode == 0


DB_FILE = "docker/compose/database/docker-compose.yml"
MON_FILE = "docker/compose/monitoring/docker-compose.yml"
db = load(DB_FILE)
mon = load(MON_FILE)
pg = db["services"]["postgres"]

# ---------------------------------------------------------------------------------------------------------
# H2 - PostgreSQL
# ---------------------------------------------------------------------------------------------------------
# Capability policy: everything dropped, nothing added back, no privilege escalation.
assert pg.get("cap_drop") == ["ALL"], "database must drop all capabilities"
assert "cap_add" not in pg, "no capability may be added back without a proven requirement"
assert "no-new-privileges:true" in pg.get("security_opt", [])
assert not pg.get("privileged") and "pid" not in pg and "network_mode" not in pg and "ipc" not in pg

# `cap_drop: ALL` is only compatible with the official entrypoint when it does not start as root (root needs
# chown/chmod/setuid for the chown + `gosu postgres` step), so a non-root numeric user matching the Alpine image is required.
assert str(pg.get("user")) == "70:70", "run as the image's postgres user (uid/gid 70 in the Alpine variant)"
assert "alpine" in pg["image"] and re.fullmatch(r"postgres:\d+\.\d+-alpine", pg["image"]), "pinned Alpine tag expected (uid 70)"
assert ":latest" not in pg["image"]

# Network exposure and lifecycle.
assert "ports" not in pg and "expose" not in pg, "PostgreSQL must not be published to the host"
net = db["networks"]["sgai_db_net"]
assert net.get("internal") is True and net.get("name") == "sgai_db_net"
assert list(pg["networks"]) == ["sgai_db_net"] and "sgai-db01" in pg["networks"]["sgai_db_net"]["aliases"]
assert pg.get("hostname") == "sgai-db01" and pg["container_name"] == "sgai-db-postgres"
assert pg.get("restart") == "no", "database must not auto-restart (resource policy: sequential heavy profiles)"

# Volumes: one named volume holding PGDATA (a subdirectory, as the image recommends), declared at top level.
assert pg["volumes"] == ["sgai_db_data:/var/lib/postgresql/data"]
assert db["volumes"]["sgai_db_data"]["name"] == "sgai_db_data"
assert pg["environment"]["PGDATA"].startswith("/var/lib/postgresql/data/") and pg["environment"]["PGDATA"] != "/var/lib/postgresql/data/"

# Secrets: required, no default, no literal value; only placeholders in the example file.
pw = pg["environment"]["POSTGRES_PASSWORD"]
assert re.fullmatch(r"\$\{POSTGRES_PASSWORD:\?[^}]+\}", pw), f"password must be a required interpolation without default: {pw}"
for key in ("POSTGRES_DB", "POSTGRES_USER"):
    assert re.fullmatch(r"\$\{" + key + r":-[A-Za-z0-9_]+\}", pg["environment"][key])
assert "POSTGRES_PASSWORD_FILE" not in pg["environment"]  # one mechanism only: env from the untracked .env

# Healthcheck: pg_isready against the same database/user as the init variables, over TCP (not the init-only socket server).
hc = pg["healthcheck"]["test"]
assert hc[0] == "CMD-SHELL" and "pg_isready" in hc[1]
cmd = hc[1]
assert "-h 127.0.0.1" in cmd and "-p 5432" in cmd, "must probe TCP 127.0.0.1:5432 (temporary init server has listen_addresses='')"
assert "-U $$POSTGRES_USER" in cmd and "-d $$POSTGRES_DB" in cmd, "must check the configured user and database ($$ = expanded inside the container)"
assert pg["healthcheck"]["start_period"] and pg["healthcheck"]["retries"] >= 3

# Resource limits stay as designed.
assert pg["deploy"]["resources"]["limits"] == {"cpus": "0.75", "memory": "1G"}

# ---------------------------------------------------------------------------------------------------------
# H3 - Monitoring
# ---------------------------------------------------------------------------------------------------------
services = mon["services"]
# Phase 21.24: alloy added; grafana is the only service with a host port (127.0.0.1:3000) and the only one on sgai_mon_edge.
assert set(services) == {"prometheus", "grafana", "loki", "alloy"}
mon_net = mon["networks"]["sgai_mon_net"]
assert mon_net["internal"] is True
assert mon["networks"]["sgai_mon_edge"].get("internal") is not True
for name, svc in services.items():
    expected_nets = ["sgai_mon_net", "sgai_mon_edge"] if name == "grafana" else ["sgai_mon_net"]
    assert svc["networks"] == expected_nets, name
    assert ":latest" not in svc["image"], name
    if name == "grafana":
        assert svc.get("ports") == ["127.0.0.1:3000:3000"], "grafana may publish only on loopback"
    else:
        assert "ports" not in svc, f"{name}: no host publishing"
    assert svc.get("cap_drop") == ["ALL"] and "cap_add" not in svc and "no-new-privileges:true" in svc.get("security_opt", []), name
    assert svc["deploy"]["resources"]["limits"]["memory"], name
    for vol in svc.get("volumes", []):
        if vol.startswith("."):  # bind mount: host file/dir must exist in the repository
            src, _dst = host_path(MON_FILE, vol)
            assert src.exists(), f"{name}: mount source missing: {src}"
            assert vol.endswith(":ro"), f"{name}: config mounts must be read-only: {vol}"
        else:  # named volume must be declared at top level
            assert vol.split(":")[0] in mon["volumes"], f"{name}: undeclared volume {vol}"
for vname, v in mon["volumes"].items():
    assert v["name"] == vname

# Prometheus: rule file is mounted where prometheus.yml looks for it, and the config is the mounted one.
prom_cfg = load("monitoring/config/prometheus.yml")
mounts = {dst: host_path(MON_FILE, v)[0] for v in services["prometheus"]["volumes"] if v.startswith(".") for dst in [host_path(MON_FILE, v)[1]]}
assert mounts["/etc/prometheus/prometheus.yml"] == (ROOT / "monitoring/config/prometheus.yml").resolve()
rule_mounts = {d: s for d, s in mounts.items() if d.startswith("/etc/prometheus/rules/")}
assert rule_mounts, "alert rules are not mounted into the container"
assert "--config.file=/etc/prometheus/prometheus.yml" in services["prometheus"]["command"]
retention = [c for c in services["prometheus"]["command"] if c.startswith("--storage.tsdb.retention.time=")]
assert retention == ["--storage.tsdb.retention.time=3d"], "planned 3-day retention must be enforced by a flag"
import fnmatch  # noqa: E402
for pattern in prom_cfg["rule_files"]:
    matched = [d for d in rule_mounts if fnmatch.fnmatch(d, pattern)]
    assert matched, f"rule_files pattern {pattern} matches no mounted rule file"
    for d in matched:
        rules = yaml.safe_load(rule_mounts[d].read_text(encoding="utf-8"))
        assert rules["groups"] and all("expr" in r for g in rules["groups"] for r in g["rules"]), d
for d in rule_mounts:  # every mounted rule file must be reachable through some rule_files pattern
    assert any(fnmatch.fnmatch(d, p) for p in prom_cfg["rule_files"]), f"{d} is mounted but not loaded"

# Scrape targets: only Prometheus itself or services of the same profile and network; no placeholders.
prom_profiles = set(services["prometheus"]["profiles"])
jobs = {j["job_name"]: [t for sc in j["static_configs"] for t in sc["targets"]] for j in prom_cfg["scrape_configs"]}
assert not any("placeholder" in j for j in jobs), "placeholder jobs must not be active scrape targets"
for job, targets in jobs.items():
    for target in targets:
        host, port = target.rsplit(":", 1)
        if host == "localhost":
            assert port == "9090" and job == "prometheus", f"localhost target only for Prometheus itself: {job} {target}"
            continue
        assert host in services, f"scrape target {target} ({job}) does not match a Compose service"
        assert set(services[host]["profiles"]) & prom_profiles, f"{host} is in another profile than Prometheus and would be down"
assert set(jobs) == {"prometheus", "grafana"}
planned = (ROOT / "monitoring/config/planned-scrape-targets.md").read_text(encoding="utf-8")
for name in ("node_exporter", "postgres_exporter", "loki", "alertmanager"):
    assert name in planned and "PLANNED" in planned, name
assert not re.search(r"node-exporter|postgres-exporter", (ROOT / "monitoring/config/prometheus.yml").read_text(encoding="utf-8"))

# Grafana: password required from the environment, no hardcoded or default credentials, provisioning wired to real files.
graf = services["grafana"]
genv = graf["environment"]
assert re.fullmatch(r"\$\{GRAFANA_ADMIN_PASSWORD:\?[^}]+\}", genv["GF_SECURITY_ADMIN_PASSWORD"]), "admin password must be a required interpolation without default"
user_m = re.fullmatch(r"\$\{GRAFANA_ADMIN_USER:-([A-Za-z0-9_]+)\}", genv["GF_SECURITY_ADMIN_USER"])
assert user_m and user_m.group(1).lower() != "admin", "default admin user name must not be the well-known `admin`"
assert genv["GF_AUTH_ANONYMOUS_ENABLED"] == "false" and genv["GF_USERS_ALLOW_SIGN_UP"] == "false"
mon_text = (ROOT / MON_FILE).read_text(encoding="utf-8") + (ROOT / "monitoring/provisioning/datasources/prometheus.yml").read_text(encoding="utf-8")
assert not re.search(r"(?i)(admin_password|password)\s*[:=]\s*['\"]?(admin|grafana|password|changeme|secret)\b", mon_text), "default or literal credentials found"
gmounts = {host_path(MON_FILE, v)[1]: host_path(MON_FILE, v)[0] for v in graf["volumes"] if v.startswith(".")}
assert set(gmounts) == {"/etc/grafana/provisioning/datasources", "/etc/grafana/provisioning/dashboards", "/var/lib/grafana/dashboards"}
# Phase 21.24: the datasources directory now holds prometheus.yml and loki.yml (Loki details are checked in test_logging_pipeline_config.py).
ds_docs = [yaml.safe_load(f.read_text(encoding="utf-8")) for f in sorted(gmounts["/etc/grafana/provisioning/datasources"].glob("*.yml"))]
assert all(doc["apiVersion"] == 1 for doc in ds_docs)
ds_list = [d for doc in ds_docs for d in doc["datasources"]]
assert sorted(d["name"] for d in ds_list) == ["Loki", "Prometheus"]
prom = next(d for d in ds_list if d["name"] == "Prometheus")
assert prom["url"] == "http://prometheus:9090" and "prometheus" in services
assert all("basicAuthPassword" not in d and "secureJsonData" not in d for d in ds_list)
prov = yaml.safe_load(next(gmounts["/etc/grafana/provisioning/dashboards"].glob("*.yml")).read_text(encoding="utf-8"))
assert prov["providers"][0]["options"]["path"] == "/var/lib/grafana/dashboards", "dashboard provider path must equal the dashboards mount"
dashboards = sorted(gmounts["/var/lib/grafana/dashboards"].glob("*.json"))
assert len(dashboards) == 6
for f in dashboards:
    data = json.loads(f.read_text(encoding="utf-8"))
    assert data["title"] and isinstance(data["panels"], list)
    assert "datasource" not in json.dumps(data) or "Prometheus" in json.dumps(data) or "sgai-prometheus" in json.dumps(data), f.name

# Loki: the mounted config is the one the process is told to read.
loki = services["loki"]
assert loki["command"] == ["-config.file=/etc/loki/config.yml"]
assert any(host_path(MON_FILE, v)[1] == "/etc/loki/config.yml" for v in loki["volumes"] if v.startswith("."))
assert services["loki"]["profiles"] == ["logging"]
assert services["alloy"]["profiles"] == ["logging"]

# ---------------------------------------------------------------------------------------------------------
# Secrets and ignore rules for both stacks
# ---------------------------------------------------------------------------------------------------------
SECRET_KEY = re.compile(r"PASSWORD|SECRET|TOKEN|API_?KEY|PRIVATE", re.I)
PLACEHOLDER = re.compile(r"(SET_ONLY_IN_LOCAL_UNTRACKED_ENV|CHANGE_ME|REPLACE_ME|<[^>]+>)")
env_examples = sorted(ROOT.glob("docker/compose/**/.env.example"))
assert {p.parent.name for p in env_examples} >= {"database", "monitoring", "web"}
for example in env_examples:
    for line in example.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, _, value = line.partition("=")
        if SECRET_KEY.search(key):
            assert PLACEHOLDER.fullmatch(value.strip()), f"{example.name}: secret-looking key {key} holds a non-placeholder value"
assert "POSTGRES_PASSWORD=SET_ONLY_IN_LOCAL_UNTRACKED_ENV" in (ROOT / "docker/compose/database/.env.example").read_text(encoding="utf-8")
assert "GRAFANA_ADMIN_PASSWORD=SET_ONLY_IN_LOCAL_UNTRACKED_ENV" in (ROOT / "docker/compose/monitoring/.env.example").read_text(encoding="utf-8")

if HAS_GIT:
    for real in (".env", "docker/compose/.env", "docker/compose/database/.env", "docker/compose/monitoring/.env", "docker/compose/web/.env"):
        assert git_ignored(real), f"{real} must be ignored by Git"
    for example in env_examples:
        assert not git_ignored(example.relative_to(ROOT).as_posix()), f"{example} must stay trackable"
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split("\n")
    assert not [f for f in tracked if re.search(r"(^|/)\.env$", f)], "a real .env file is tracked"
    # new config files must be trackable (not swallowed by .gitignore)
    for rel in ("monitoring/provisioning/datasources/prometheus.yml", "monitoring/provisioning/dashboards/dashboards.yml",
                "monitoring/config/planned-scrape-targets.md"):
        assert not git_ignored(rel), rel

# ---------------------------------------------------------------------------------------------------------
# SQL (static syntax sanity; PostgreSQL is not available)
# ---------------------------------------------------------------------------------------------------------
sql_files = [ROOT / "database/schema/migrations/001_initial_schema.sql", *sorted((ROOT / "database/monitoring/queries").glob("*.sql"))]
try:
    import sqlparse  # type: ignore
except ImportError:  # fallback keeps the check meaningful without the optional library
    sqlparse = None
for f in sql_files:
    text = f.read_text(encoding="utf-8")
    assert text.count("(") == text.count(")"), f"unbalanced parentheses in {f.name}"
    statements = [s for s in (sqlparse.split(text) if sqlparse else text.split(";")) if re.sub(r"--[^\n]*", "", s).strip()]
    assert statements, f.name
    assert text.rstrip().endswith(";"), f"{f.name}: last statement not terminated"
    if sqlparse:
        assert all(sqlparse.parse(s)[0].get_type() in {"CREATE", "SELECT", "UNKNOWN"} for s in statements), f.name
print("PASS Phase 21.7 H2/H3 static configuration checks (Docker, PostgreSQL, Prometheus, Grafana, Loki not run)")
