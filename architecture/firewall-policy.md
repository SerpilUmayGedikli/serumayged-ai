# Firewall Policy — DENY BY DEFAULT

| Rule ID | Source | Destination | Protocol | Port | Action | Direction | Business justification | Logging |
|---|---|---|---|---|---|---|---|---|
|FW-001|Corporate LAN|DMZ|TCP|443|ALLOW|intra|Internal web access|allow|
|FW-002|Management|Server Network|TCP|22,3389|ALLOW|intra|Authorized administration|allow|
|FW-003|AI & Research|Database|TCP|5432|ALLOW|intra|Approved data access|allow|
|FW-004|Backup|Server Network|TCP|22,443,8007|ALLOW|intra|Backup jobs|allow|
|FW-005|Management|Server Network|UDP/TCP|53|ALLOW|intra|DNS administration/use|allow|
|FW-999|ANY|ANY|ANY|ANY|DENY|any|Default deny|deny|

HTTPS is only Corporate→DMZ unless an approved exception exists. SSH/RDP only Management→approved Servers; PostgreSQL only approved AI/app sources→Database; DNS only designated clients→internal DNS. Monitoring requires a future explicit rule to monitored service ports, not blanket access. Rules are design data only and are not applied to any firewall.
