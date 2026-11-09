# Group Policy Design — Planned

| GPO | Target OU | Purpose / priority | Dependency / exception / test / rollback |
|---|---|---|---|
| Baseline Password & Lockout | Domain | password/lockout baseline, high | approved values; pilot OU; unlink/restore prior backup |
| Screen Lock | Users/Workstations | session protection, high | approved kiosk exception; pilot; unlink |
| Defender / Firewall | Workstations/Servers | endpoint protection, high | documented app exception; pilot; unlink |
| Updates | Workstations/Servers | patch cadence, high | maintenance window; test ring; pause/unlink |
| PowerShell & Audit Logging | Servers/Admins | audit evidence, high | log capacity; test event; unlink |
| RDP / Local Admin | Servers | restricted administration, high | delegated group only; test admin path; unlink |
| Removable Storage | Workstations | data loss reduction, medium | business exception; pilot; unlink |
| Application Control | Workstations/Servers | approved execution paths, high | compatibility test; staged rollback |
| Security Baseline | Workstations/Servers | hardened defaults, high | vendor/app test; versioned rollback |

No GPO is created or linked.
