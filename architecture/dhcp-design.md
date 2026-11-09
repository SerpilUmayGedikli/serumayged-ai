# DHCP Design

DHCP follows Discover → Offer → Request → Acknowledge (DORA). A scope supplies an address, gateway option (3), DNS option (6), lease duration and exclusions; a relay forwards requests across VLANs. Servers use documented static reservations/addresses outside pools.

| VLAN / scope | Pool | Lease | Gateway / DNS | Exclusions |
|---|---|---|---|---|
|10 Corporate|10.30.10.100–199|8h|.1 / planned 10.30.20.10|.1–.99, .200–.254|
|30 Management|10.30.30.100–149|8h|.1 / planned DNS|.1–.99, .150–.254|
|40 AI|10.30.40.100–149|8h|.1 / planned DNS|.1–.99, .150–.254|
|70 Guest|10.30.70.50–220|4h|.1 / public-safe resolver policy later|.1–.49, .221–.254|
|90 VPN|10.30.90.100–180|8h|.1 / planned DNS|.1–.99, .181–.254|

Server, Database, DMZ and Backup VLANs have no general DHCP pool. No DHCP service, relay or Windows setting is created.
