"""Phase 21.31A mon01-alerting lab static checks (offline). Reads labs/mon01-alerting/ and monitoring compose only."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs" / "mon01-alerting"
MON_COMPOSE = ROOT / "docker" / "compose" / "monitoring" / "docker-compose.yml"


def text(rel: str) -> str:
    return (LAB / rel).read_text(encoding="utf-8")


# ---------------------------------------------------------------- Prometheus image tag equals the monitoring compose tag
mon = yaml.safe_load(MON_COMPOSE.read_text(encoding="utf-8"))
mon_prom = mon["services"]["prometheus"]["image"]
lab = yaml.safe_load(text("docker-compose.yml"))
assert lab["services"]["prometheus"]["image"] == mon_prom, (lab["services"]["prometheus"]["image"], mon_prom)
print(f"PASS prometheus image equals monitoring compose tag ({mon_prom})")

# ---------------------------------------------------------------- alert rules
rules = yaml.safe_load(text("prometheus/rules/sgai-alerts.yml"))["groups"][0]
by_name = {r["alert"]: r for r in rules["rules"]}
expected = {
    "SgaiPostgresDown": ("pg_up == 0", "15s", "critical"),
    "SgaiTargetDown": ("up == 0", "30s", "warning"),
    "SgaiPostgresConnectionsHigh": ("sum(pg_stat_activity_count) > 50", "1m", "warning"),
}
assert set(by_name) == set(expected), sorted(by_name)
for alert, (expr, duration, severity) in expected.items():
    rule = by_name[alert]
    assert rule["expr"] == expr, (alert, rule["expr"])
    assert rule["for"] == duration, (alert, rule["for"])
    assert rule["labels"]["severity"] == severity, (alert, rule["labels"])
    for field in ("summary", "description", "runbook"):
        assert rule["annotations"].get(field), f"{alert}: annotation {field} missing"
print("PASS three alert rules with expr, for, severity, summary, description, runbook")

# ---------------------------------------------------------------- Alertmanager template
am = yaml.safe_load(text("alertmanager/alertmanager.yml.tmpl"))
receivers = {r["name"]: r for r in am["receivers"]}
assert set(receivers) == {"sgai-sysadmins", "sgai-ops"}, sorted(receivers)
assert receivers["sgai-sysadmins"]["email_configs"][0]["to"] == "sysadmins@ad.serumayged.test"
assert receivers["sgai-ops"]["email_configs"][0]["to"] == "ops@ad.serumayged.test"
for name in receivers:
    assert all(cfg.get("send_resolved") is True for cfg in receivers[name]["email_configs"]), name
assert am["inhibit_rules"], "inhibit rule missing"
inhibit = am["inhibit_rules"][0]
assert inhibit["source_matchers"] == ['alertname="SgaiPostgresDown"'], inhibit
assert inhibit["target_matchers"] == ['alertname="SgaiPostgresConnectionsHigh"'], inhibit
raw = text("alertmanager/alertmanager.yml.tmpl")
assert not re.search(r"(password|passwd|secret|token)\s*:\s*\S", raw, re.IGNORECASE), "plaintext secret in template"
print("PASS Alertmanager template: two receivers, send_resolved, inhibit rule, no plaintext secret")

# ---------------------------------------------------------------- run.ps1 scenario names and tool steps
run = text("run.ps1")
scenarios = [
    "A1-targets-up", "A2-metrics-exist", "A3-no-alerts-baseline", "A4-postgres-down", "A5-alert-firing",
    "A6-email-firing", "A7-inhibit", "A8-postgres-up", "A9-alert-resolved", "A10-email-resolved",
    "A11-exporter-down", "A12-timing",
]
for scenario in scenarios:
    assert f"'{scenario}'" in run or f"'{scenario}'" in run.replace("'A4", "'A4"), scenario
assert "A4" in run and "stop', 'postgres'" in run, "A4 must stop postgres"
assert "check rules" in run and "check config" in run and "check-config" in run, "promtool/amtool steps missing"
print(f"PASS run.ps1: {len(scenarios)} scenario names, promtool and amtool steps")

# ---------------------------------------------------------------- compose: no host ports, internal network
compose = yaml.safe_load(text("docker-compose.yml"))
for svc, body in compose["services"].items():
    assert "ports" not in body, f"{svc}: host ports are not allowed in this lab"
assert compose["networks"]["sgai_lab_mon01_alerting_net"]["internal"] is True
print("PASS compose: no host ports, internal network")

# ---------------------------------------------------------------- negative checks (in memory)
def rules_with(mutator) -> dict:
    data = yaml.safe_load(text("prometheus/rules/sgai-alerts.yml"))
    mutator(data["groups"][0]["rules"])
    return data


def find_violations(data: dict) -> list[str]:
    problems = []
    rule_list = data["groups"][0]["rules"]
    names = {r["alert"]: r for r in rule_list}
    for alert, (expr, duration, severity) in expected.items():
        if alert not in names:
            problems.append(f"{alert}: missing")
            continue
        rule = names[alert]
        if rule.get("for") != duration:
            problems.append(f"{alert}: for must be {duration}")
        if rule.get("labels", {}).get("severity") != severity:
            problems.append(f"{alert}: severity must be {severity}")
        for field in ("summary", "description", "runbook"):
            if not rule.get("annotations", {}).get(field):
                problems.append(f"{alert}: {field} missing")
    return problems


def am_violations(data: dict) -> list[str]:
    problems = []
    if not data.get("inhibit_rules"):
        problems.append("inhibit rule missing")
    for receiver in data.get("receivers", []):
        for cfg in receiver.get("email_configs", []):
            if cfg.get("send_resolved") is not True:
                problems.append(f"{receiver['name']}: send_resolved must be true")
    for receiver in data.get("receivers", []):
        for cfg in receiver.get("email_configs", []):
            if receiver["name"] == "sgai-ops" and not cfg["to"].endswith("@ad.serumayged.test"):
                problems.append("ops receiver domain wrong")
    return problems


assert find_violations(yaml.safe_load(text("prometheus/rules/sgai-alerts.yml"))) == []
assert am_violations(am) == []

def prom_image_violations(image: str) -> list[str]:
    return [] if image == mon_prom else [f"prometheus image {image} differs from monitoring compose {mon_prom}"]


assert prom_image_violations(lab["services"]["prometheus"]["image"]) == []
assert prom_image_violations("prom/prometheus:v3.2.0"), "negative not detected: prometheus image tag differs"
print("PASS negative detected: prometheus image tag differs from monitoring compose")

NEG_RULES = [
    ("for removed", lambda rs: rs[0].pop("for")),
    ("severity missing", lambda rs: rs[0]["labels"].pop("severity")),
]
for label, mutate in NEG_RULES:
    found = find_violations(rules_with(mutate))
    assert found, f"negative not detected: {label}"
    print(f"PASS negative detected: {label}")

def mutate_am(data, change):
    change(data)
    return data

NEG_AM = [
    ("send_resolved false", lambda d: d["receivers"][0]["email_configs"][0].update(send_resolved=False)),
    ("inhibit rule removed", lambda d: d.update(inhibit_rules=[])),
    ("ops domain wrong", lambda d: d["receivers"][1]["email_configs"][0].update(to="ops@example.com")),
]
for label, change in NEG_AM:
    data = yaml.safe_load(text("alertmanager/alertmanager.yml.tmpl"))
    found = am_violations(mutate_am(data, change))
    assert found, f"negative not detected: {label}"
    print(f"PASS negative detected: {label}")

print("PASS Phase 21.31A mon01-alerting lab (static)")
