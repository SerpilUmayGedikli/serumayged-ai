# Fictional IPv4 Addressing Plan

`10.30.0.0/16` is reserved only as a proposed lab design and must be checked against the real network before use. Each /24 has mask `255.255.255.0`, 254 usable hosts, and is non-overlapping.

| Zone | Network / CIDR | Gateway | Usable range | Broadcast | VLAN | DHCP / capacity |
|---|---|---|---|---|---:|---|
| Corporate | 10.30.10.0/24 | 10.30.10.1 | .2–.254 | .255 | 10 | .100–.199; 100 leases |
| Server | 10.30.20.0/24 | 10.30.20.1 | .2–.254 | .255 | 20 | static; 254 hosts |
| Management | 10.30.30.0/24 | 10.30.30.1 | .2–.254 | .255 | 30 | .100–.149; 50 leases |
| AI Research | 10.30.40.0/24 | 10.30.40.1 | .2–.254 | .255 | 40 | .100–.149; 50 leases |
| Database | 10.30.50.0/24 | 10.30.50.1 | .2–.254 | .255 | 50 | static; 254 hosts |
| DMZ | 10.30.60.0/24 | 10.30.60.1 | .2–.254 | .255 | 60 | static; 254 hosts |
| Guest | 10.30.70.0/24 | 10.30.70.1 | .2–.254 | .255 | 70 | .50–.220; 171 leases |
| Backup | 10.30.80.0/24 | 10.30.80.1 | .2–.254 | .255 | 80 | static; 254 hosts |
| VPN | 10.30.90.0/24 | 10.30.90.1 | .2–.254 | .255 | 90 | .100–.180; 81 leases |

Canonical testable data is `network/config/network-plan.json`; the validator calculates CIDR boundaries and overlap rather than trusting this table.
