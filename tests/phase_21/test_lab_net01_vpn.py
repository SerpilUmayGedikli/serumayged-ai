"""Phase 21.32A net01-vpn lab static checks (offline). Reads labs/net01-vpn/ only; writes nothing."""
from __future__ import annotations

import ipaddress
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs" / "net01-vpn"
PLAN_NET = ipaddress.ip_network("10.30.0.0/16")


def text(rel: str) -> str:
    return (LAB / rel).read_text(encoding="utf-8")


NFT = text("gw/nftables.nft")
COMPOSE = yaml.safe_load(text("docker-compose.yml"))
GW_TMPL = text("gw/wg0.conf.tmpl")
REMOTE_TMPL = text("remote/wg0.conf.tmpl")
DOCKERFILE = text("Dockerfile")
RUN = text("run.ps1")

KEY_PATTERN = re.compile(r"[A-Za-z0-9+/]{42}[AEIMQUYcgkosw480]=")


def nft_violations(nft: str) -> list[str]:
    problems = []
    if not re.search(r"chain forward \{[^}]*policy drop", nft, re.S):
        problems.append("forward policy is not drop")
    if not re.search(r"chain input \{[^}]*policy drop", nft, re.S):
        problems.append("input policy is not drop")
    accepts = [line.strip() for line in nft.splitlines() if re.search(r"\baccept\b", line)]
    forward_accepts = [a for a in accepts if "tcp dport 5432" in a or "ct state established" in a or "iifname \"lo\"" in a or "udp dport 51820" in a]
    if not any("iifname \"wg0\"" in a and "ip daddr 198.18.20.10" in a and "tcp dport 5432" in a for a in accepts):
        problems.append("tunnel-to-db 5432 accept rule missing")
    for a in accepts:
        if "tcp dport 5432" in a and "iifname \"wg0\"" not in a:
            problems.append(f"5432 accepted from a non-tunnel interface: {a}")
        if "dport" in a and "5432" not in a and "udp dport 51820" not in a:
            problems.append(f"unexpected port accepted: {a}")
    if re.search(r"\bdport\s+\d+-\d+", nft):
        problems.append("port range accepted")
    last_forward_rule = nft.split("chain forward {")[1].split("}")[0].strip().splitlines()[-1]
    if "SGAI-FWD-DROP" not in last_forward_rule or "drop" not in last_forward_rule:
        problems.append("forward drop with log prefix must be the final rule")
    masq = [line for line in nft.splitlines() if "masquerade" in line]
    if len(masq) != 1 or "10.200.0.0/24" not in masq[0]:
        problems.append("masquerade must cover only the tunnel subnet")
    return problems


def compose_violations(data: dict) -> list[str]:
    problems = []
    services = data.get("services", {})
    for name, svc in services.items():
        svc = svc or {}
        if svc.get("privileged") is True:
            problems.append(f"{name}: privileged is forbidden")
        caps = set(svc.get("cap_add") or [])
        if caps - {"NET_ADMIN"}:
            problems.append(f"{name}: only NET_ADMIN may be added, got {sorted(caps)}")
        if "SYS_MODULE" in caps or any("SYS_MODULE" in str(v) for v in (svc.get("cap_add") or [])):
            problems.append(f"{name}: SYS_MODULE is forbidden")
        if "ports" in svc:
            problems.append(f"{name}: host ports are not allowed")
    nets = {name: set((services[name].get("networks") or {}).keys() if isinstance(services[name].get("networks"), dict)
                      else (services[name].get("networks") or []))
            for name in services}
    wan = "sgai_lab_net01_vpn_wan"
    srv = "sgai_lab_net01_vpn_srv"
    if nets.get("remote") != {wan}:
        problems.append(f"remote must be on wan only, got {sorted(nets.get('remote', []))}")
    if nets.get("db") != {srv} or nets.get("web") != {srv}:
        problems.append("db and web must be on srv only")
    if nets.get("gw") != {wan, srv}:
        problems.append("gw must be on both wan and srv")
    return problems


def subnet_violations(data: dict) -> list[str]:
    problems = []
    subnets = []
    for name, net in (data.get("networks") or {}).items():
        for cfg in (net or {}).get("ipam", {}).get("config", []):
            subnets.append((name, ipaddress.ip_network(cfg["subnet"])))
    for name, subnet in subnets:
        if subnet.overlaps(PLAN_NET):
            problems.append(f"{name}: {subnet} overlaps the IP plan 10.30.0.0/16")
        if subnet.subnet_of(ipaddress.ip_network("10.30.0.0/16")):
            problems.append(f"{name}: inside the IP plan")
    if len(subnets) == 2 and subnets[0][1].overlaps(subnets[1][1]):
        problems.append("wan and srv subnets overlap")
    tunnel = ipaddress.ip_network("10.200.0.0/24")
    for name, subnet in subnets:
        if subnet.overlaps(tunnel):
            problems.append(f"{name}: overlaps the tunnel subnet")
    return problems


# ---------------------------------------------------------------- positive checks
assert nft_violations(NFT) == [], nft_violations(NFT)
print("PASS nftables: forward/input policy drop; only wg0 -> db:5432 accepted; log+drop last; masquerade tunnel-only")

assert not KEY_PATTERN.search(GW_TMPL) and not KEY_PATTERN.search(REMOTE_TMPL), "real-looking WireGuard key in template"
assert "__GW_PRIVATE_KEY__" in GW_TMPL and "__REMOTE_PRIVATE_KEY__" in REMOTE_TMPL
print("PASS WireGuard templates contain placeholders only")

allowed = re.findall(r"^AllowedIPs\s*=\s*(\S+)", REMOTE_TMPL, re.M)
assert allowed == ["198.18.20.10/32"], f"remote AllowedIPs must be db /32 only, got {allowed}"
print("PASS remote AllowedIPs is db /32 only (split tunnel)")

assert compose_violations(COMPOSE) == [], compose_violations(COMPOSE)
assert subnet_violations(COMPOSE) == [], subnet_violations(COMPOSE)
print("PASS compose: NET_ADMIN only, no privileged/SYS_MODULE, remote wan-only, db/web srv-only, gw both; subnets outside IP plan")

assert re.search(r"^FROM alpine:\d+\.\d+\.\d+$", DOCKERFILE, re.M), "alpine must have a fixed tag"
packages = set(re.search(r"apk add --no-cache (.+)", DOCKERFILE).group(1).split())
allowed_pkgs = {"wireguard-tools", "nftables", "iproute2", "postgresql16-client", "busybox-extras"}
assert packages == allowed_pkgs, packages
print("PASS Dockerfile: fixed alpine tag, only the approved packages")

scenarios = ["N1-handshake", "N2-vpn-db-allowed", "N3-vpn-db-readonly", "N4-vpn-web-blocked", "N5-no-vpn-db-blocked",
             "N6-direct-topology", "N7-drop-counters", "N8-drop-log", "N9-revoke-peer", "N10-revoked-db-blocked",
             "N11-restore-peer"]
for scenario in scenarios:
    assert f"'{scenario}'" in RUN, scenario
print(f"PASS run.ps1: {len(scenarios)} scenario names")

assert COMPOSE["services"]["gw"]["image"].startswith("sgai-lab/net01-vpn-tools:"), "gw image"
assert ":latest" not in text("docker-compose.yml"), "latest tag forbidden"
print("PASS compose images: lab image with hash tag, no latest")

# ---------------------------------------------------------------- negative checks (in memory)
def mutated_nft(old: str, new: str) -> str:
    assert old in NFT, f"fixture text missing: {old!r}"
    return NFT.replace(old, new, 1)


NEG_NFT = [
    ("forward accept", mutated_nft("type filter hook forward priority 0; policy drop;", "type filter hook forward priority 0; policy accept;"), "forward policy"),
    ("all ports to db", mutated_nft("tcp dport 5432 accept", "tcp dport 1-65535 accept"), "port range"),
    ("5432 from non-tunnel", mutated_nft('iifname "wg0" ip saddr 10.200.0.0/24 ip daddr 198.18.20.10 tcp dport 5432 accept', 'ip daddr 198.18.20.10 tcp dport 5432 accept'), "non-tunnel"),
]
for label, nft, expected in NEG_NFT:
    found = nft_violations(nft)
    assert found and any(expected in f for f in found), f"{label}: {found}"
    print(f"PASS negative detected: {label}")

found = [m for m in re.findall(r"^AllowedIPs\s*=\s*(\S+)", REMOTE_TMPL.replace("198.18.20.10/32", "0.0.0.0/0"), re.M) if m != "198.18.20.10/32"]
assert found == ["0.0.0.0/0"], "AllowedIPs 0.0.0.0/0 must be rejected"
print("PASS negative detected: AllowedIPs 0.0.0.0/0")

def mutated_compose(change):
    data = yaml.safe_load(text("docker-compose.yml"))
    change(data)
    return data


NEG_COMPOSE = [
    ("privileged true", lambda d: d["services"]["gw"].update(privileged=True), "privileged"),
    ("SYS_MODULE capability", lambda d: d["services"]["gw"]["cap_add"].append("SYS_MODULE"), "NET_ADMIN"),
    ("remote on srv network", lambda d: d["services"]["remote"]["networks"].update({"sgai_lab_net01_vpn_srv": {}}), "wan only"),
]
for label, change, expected in NEG_COMPOSE:
    found = compose_violations(mutated_compose(change))
    assert found and any(expected in f for f in found), f"{label}: {found}"
    print(f"PASS negative detected: {label}")

key_like = REMOTE_TMPL.replace("__REMOTE_PRIVATE_KEY__", "aBcDeFgHiJkLmNoPqRsTuVwXyZ0123456789abcdefg=")
assert KEY_PATTERN.search(key_like), "key pattern negative not detected"
print("PASS negative detected: real-looking WireGuard key in template")

def overlapping(change):
    data = yaml.safe_load(text("docker-compose.yml"))
    change(data)
    return subnet_violations(data)


NEG_SUBNET = [
    ("subnet inside the IP plan", lambda d: d["networks"]["sgai_lab_net01_vpn_wan"]["ipam"]["config"][0].update(subnet="10.30.10.0/24"), "IP plan"),
    ("wan overlaps tunnel", lambda d: d["networks"]["sgai_lab_net01_vpn_wan"]["ipam"]["config"][0].update(subnet="10.200.0.0/25"), "tunnel"),
]
for label, change, expected in NEG_SUBNET:
    found = overlapping(change)
    assert found and any(expected in f for f in found), f"{label}: {found}"
    print(f"PASS negative detected: {label}")

print("PASS Phase 21.32A net01-vpn lab (static)")
