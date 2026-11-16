"""Offline regression test for the architecture decisions ADR-P21-001...009 (approved 2026-11-16).

Static only. It checks that the central plan, the architecture documents, the portal text and the Compose files stay
consistent with the approved decisions; it does not verify any real network, DNS, firewall or service.
"""
from __future__ import annotations

import ipaddress
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def text(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


plan = json.loads(text("network/config/network-plan.json"))
zones = {z["name"]: z for z in plan["networks"]}
dns = {r["name"]: r["value"] for r in plan["dns_records"]}
inventory = text("architecture/server-inventory.md")
status = text("docs/project/project-status.md")
fw_doc = text("architecture/firewall-policy.md")
dns_doc = text("architecture/dns-design.md")


def row(doc: str, key: str) -> str:
    matches = [l for l in doc.splitlines() if l.startswith(f"| {key} |")]
    assert matches, f"no table row for {key}"
    return chr(10).join(matches)  # a document may list a server in more than one table


def in_zone(ip: str, zone: str) -> bool:
    return ipaddress.ip_address(ip) in ipaddress.ip_network(zones[zone]["cidr"])


# --- central plan <-> DNS document (applies to every server) -------------------------------------------------
dns_md = dict(re.findall(r"\|\s*(sgai-[a-z0-9]+\.ad\.serumayged\.test)\s*\|\s*A\s*\|\s*([0-9.]+)\s*\|", dns_doc))
assert dns_md == dns, f"dns-design.md and network-plan.json differ: {set(dns.items()) ^ set(dns_md.items())}"
for line in status.splitlines():
    m = re.match(r"\| (SGAI-[A-Z0-9]+) \|.*?`(10\.30\.\d+\.\d+)`", line)
    if m:
        assert dns.get(m.group(1).lower() + ".ad.serumayged.test") == m.group(2), f"project-status address mismatch for {m.group(1)}"

# --- ADR-P21-001: BKP01 address ------------------------------------------------------------------------------
backup_zone = zones["Backup Network"]
bkp = dns["sgai-bkp01.ad.serumayged.test"]
assert bkp == "10.30.80.10" and backup_zone["static_ips"] == ["10.30.80.10"] and backup_zone["dhcp_pool"] is None
assert in_zone(bkp, "Backup Network") and bkp not in (backup_zone["gateway"], str(ipaddress.ip_network(backup_zone["cidr"]).broadcast_address))
assert sum(1 for v in dns.values() if v == bkp) == 1, "address must be unique in the DNS plan"
backup_doc = text("architecture/backup-architecture.md")
assert "10.30.80.10" in backup_doc and "PLANNED" in backup_doc and "collision check" in backup_doc
assert "NOT_DEFINED" not in backup_doc.split("\n\n")[0], "BKP01 address must no longer be described as NOT_DEFINED"
assert "10.30.80.10" in row(inventory, "SGAI-BKP01") and "10.30.80.10" in row(status, "SGAI-BKP01")
portal = text("web/nginx/html/index.html")
assert "IP/DNS NOT_DEFINED" not in portal and "10.30.80.10 (PLANNED)" in portal

# --- ADR-P21-002: single backup tool candidate, 8007 only for PBS ---------------------------------------------
fw = {r["id"]: r for r in plan["firewall_rules"]}
assert "8007" not in fw["FW-004"]["port"] and fw["FW-004"]["port"] == "22,443"
assert "8007" not in row(fw_doc.replace("|FW-004|", "| FW-004 |"), "FW-004"), "default FW-004 rule must not contain the PBS port"
assert "PBS" in fw_doc and "8007" in fw_doc  # documented as PBS-only
assert "Restic" in row(inventory, "SGAI-BKP01") and "PBS or Linux" not in inventory
for doc in ("architecture/technology-stack.md", "docs/project/project-status.md"):
    assert "Restic/Borg" not in text(doc), f"{doc}: Restic and Borg must not be listed together as the tool set"
assert "Restic is the single primary candidate" in backup_doc

# --- ADR-P21-003: K8S01 planning profile ------------------------------------------------------------------------
vms = {v["name"]: v for v in yaml.safe_load(text("virtualization/vm-inventory/logical-vms.yaml"))["vms"]}
k8s = vms["SGAI-K8S01"]["resources"]
assert k8s["vcpu"] == 2 and 2048 <= k8s["memory_mib"] <= 4096, k8s
assert "2 vCPU" in row(inventory, "SGAI-K8S01") and "2–4 GB" in row(inventory, "SGAI-K8S01")

# --- ADR-P21-004: no hypervisor selected, Home limitation recorded -----------------------------------------------
virt = text("architecture/virtualization-architecture.md")
assert "Seçilmedi" in virt and "Windows 11 **Home**" in virt and "VM host değildir" in virt

# --- ADR-P21-005: AI01/MLO01 in Server VLAN 20; VLAN 40 = research clients only -----------------------------------
for host, ip in (("sgai-ai01", "10.30.20.13"), ("sgai-mlo01", "10.30.20.14")):
    assert dns[f"{host}.ad.serumayged.test"] == ip and in_zone(ip, "Server Network") and not in_zone(ip, "AI & Research")
    assert ip in zones["Server Network"]["static_ips"]
assert zones["AI & Research"]["static_ips"] == [] and zones["AI & Research"]["vlan"] == 40
assert "Server VLAN 20" in row(inventory, "SGAI-AI01") and "Server VLAN 20" in row(inventory, "SGAI-MLO01")
assert "research clients only" in text("architecture/network-architecture.md")
assert "AI compute / MLOps" not in portal

# --- ADR-P21-006: planned flows documented, none active -------------------------------------------------------------
for pid in ("P-AI-DB", "P-MLO-DB", "P-MON-DB", "P-CORP-DC"):
    assert pid in fw_doc and f"| {pid} |" in fw_doc
assert sorted(fw) == ["FW-001", "FW-002", "FW-003", "FW-004", "FW-005", "FW-999"], "planned flows must not appear as active rules"
assert not any(r["id"].startswith("P-") for r in plan["firewall_rules"])
mon_row = row(fw_doc, "P-MON-DB")
assert "9187" in mon_row and "not 5432" in mon_row
corp_row = row(fw_doc, "P-CORP-DC")
assert "DNS 53" in corp_row and "no wide dynamic RPC range" in corp_row
assert all("PLANNED" in row(fw_doc, p) for p in ("P-AI-DB", "P-MLO-DB", "P-MON-DB", "P-CORP-DC"))

# --- ADR-P21-007: WEB01 is not a DB client; Compose unchanged ----------------------------------------------------------
dba = text("architecture/database-architecture.md")
assert "SGAI-WEB01 application layer" not in dba and "not SGAI-WEB01" in dba and "not a PostgreSQL client" in dba
for compose in (ROOT / "docker/compose").glob("*/docker-compose.yml"):
    assert "sgai_data_net" not in compose.read_text(encoding="utf-8"), "the data network is a decision, not yet a Compose definition"
db_compose = yaml.safe_load(text("docker/compose/database/docker-compose.yml"))
assert db_compose["networks"]["sgai_db_net"]["internal"] is True and "ports" not in db_compose["services"]["postgres"]

# --- ADR-P21-008: 11 logical servers + 2 logical roles -----------------------------------------------------------------
servers = [m for m in re.findall(r"^\| (SGAI-[A-Z0-9]+) \|", inventory.split("## Logical roles")[0], re.M)]
assert len(servers) == 11 and len(set(servers)) == 11, servers
roles_section = inventory.split("## Logical roles")[1]
assert "SGAI-SEC01" in roles_section and "SGAI-AUTO01" in roles_section and "11 logical servers and 2 logical roles" in roles_section
assert not any(k in dns for k in ("sgai-sec01.ad.serumayged.test", "sgai-auto01.ad.serumayged.test"))
assert "2 logical roles" in text("architecture/final-enterprise-architecture.md")

# --- ADR-P21-009: Nginx names and DNS --------------------------------------------------------------------------------------
assert "| web.ad.serumayged.test | CNAME | sgai-web01.ad.serumayged.test" in dns_doc
for name in ("health", "app", "api", "web"):
    assert f"{name}.ad.serumayged.test" not in dns, f"{name} must not be an A record in the plan"
assert "No DNS records are planned for `health.`, `app.` or `api.ad.serumayged.test`" in dns_doc
print("PASS Phase 21.9 architecture decision consistency (ADR-P21-001...009; static, no real network or service checked)")
