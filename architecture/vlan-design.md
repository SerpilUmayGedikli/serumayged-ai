# VLAN Design

| ID | Name | Subnet / gateway | DHCP | Allowed | Denied by default |
|---:|---|---|---|---|---|
|10|Corporate|10.30.10.0/24 / .1|yes|HTTPS to DMZ, DNS|DB/admin/backup|
|20|Servers|10.30.20.0/24 / .1|no|management, monitoring|Guest/DMZ initiated|
|30|Management|10.30.30.0/24 / .1|yes|SSH/RDP approved targets|general lateral access|
|40|AI Research|10.30.40.0/24 / .1|yes|model/approved DB|backup/admin|
|50|Database|10.30.50.0/24 / .1|no|approved TCP 5432|all other clients|
|60|DMZ|10.30.60.0/24 / .1|no|published HTTPS/DNS needed|internal initiation|
|70|Guest|10.30.70.0/24 / .1|yes|Internet|all internal|
|80|Backup|10.30.80.0/24 / .1|no|backup flows|user/Internet|
|90|VPN|10.30.90.0/24 / .1|yes|authorized services|broad internal access|

802.1Q adds a VLAN tag on a trunk carrying multiple VLANs; an access port carries one untagged endpoint VLAN. Inter-VLAN routing happens at an L3 gateway/firewall and must apply the firewall policy. No switch, trunk or router is configured in this phase.
