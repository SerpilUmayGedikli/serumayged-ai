#!/usr/bin/env python3
"""Validate fictional SGAI network design data only; it never accesses a network."""
import argparse, ipaddress, json, sys
from pathlib import Path

REQUIRED_RULE = {"id", "source", "destination", "protocol", "port", "action", "direction", "justification", "logging"}
def validate(data):
    errors, warnings = [], []
    networks, names, vlans, allocated = [], set(), set(), set()
    for item in data.get("networks", []):
        name = item.get("name", "<unnamed>")
        try: net = ipaddress.ip_network(item["cidr"], strict=True)
        except (KeyError, ValueError) as exc: errors.append(f"{name}: invalid CIDR ({exc})"); continue
        if name in names: errors.append(f"duplicate network name: {name}")
        names.add(name)
        if item.get("vlan") in vlans: errors.append(f"duplicate VLAN ID: {item.get('vlan')}")
        vlans.add(item.get("vlan")); networks.append((name, net))
        try: gateway = ipaddress.ip_address(item["gateway"]); assert gateway in net and gateway not in (net.network_address, net.broadcast_address)
        except (KeyError, ValueError, AssertionError): errors.append(f"{name}: gateway is not a usable address in subnet")
        for address in item.get("static_ips", []):
            try:
                ip = ipaddress.ip_address(address); assert ip in net and ip not in (net.network_address, net.broadcast_address)
                if ip in allocated: errors.append(f"duplicate static IP: {ip}")
                allocated.add(ip)
            except (ValueError, AssertionError): errors.append(f"{name}: invalid static IP {address}")
        pool = item.get("dhcp_pool")
        if pool:
            try:
                start, end = map(ipaddress.ip_address, pool.split("-")); assert start in net and end in net and start <= end
                if any(start <= ip <= end for ip in allocated): errors.append(f"{name}: static IP conflicts with DHCP pool")
            except (ValueError, AssertionError): errors.append(f"{name}: invalid DHCP pool {pool}")
    for i, (name, net) in enumerate(networks):
        for other, other_net in networks[i + 1:]:
            if net.overlaps(other_net): errors.append(f"subnet overlap: {name} / {other}")
    for record in data.get("dns_records", []):
        if not {"name", "type", "value"}.issubset(record): errors.append("DNS record missing required fields")
        elif record["type"] == "A":
            try:
                if ipaddress.ip_address(record["value"]) not in allocated: warnings.append(f"DNS A value not in static allocation: {record['name']}")
            except ValueError: errors.append(f"invalid DNS A value: {record['name']}")
    for rule in data.get("firewall_rules", []):
        missing = REQUIRED_RULE - rule.keys()
        if missing: errors.append(f"firewall rule {rule.get('id','<unknown>')} missing: {','.join(sorted(missing))}")
        elif rule["source"] not in names | {"ANY"} or rule["destination"] not in names | {"ANY"}: errors.append(f"firewall rule {rule['id']} has missing network reference")
    return errors, warnings
def main():
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument("plan", nargs="?", default=Path(__file__).parents[1] / "config" / "network-plan.json", type=Path); parser.add_argument("--json", action="store_true"); args = parser.parse_args()
    try: data = json.loads(args.plan.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc: print(f"Cannot read plan: {exc}", file=sys.stderr); return 2
    errors, warnings = validate(data); result = {"valid": not errors, "errors": errors, "warnings": warnings}
    print(json.dumps(result, indent=2) if args.json else "\n".join(["VALID" if not errors else "INVALID", *[f"ERROR: {x}" for x in errors], *[f"WARNING: {x}" for x in warnings]]))
    return 0 if not errors else 1
if __name__ == "__main__": raise SystemExit(main())
