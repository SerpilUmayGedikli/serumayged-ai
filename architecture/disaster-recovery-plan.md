# Disaster Recovery Plan (Design Only)

| Scenario | Detection / containment | Prerequisite and recovery | Validation / RPO-RTO |
|---|---|---|---|
| file/config deletion | alert/version review; stop changes | approved immutable copy; restore isolated copy | checksum/review; targets NOT_DEFINED |
| PostgreSQL corruption/loss/WAL missing | DB alert; preserve evidence | verified logical backup; WAL/PITR only if archive exists | isolated restore; targets NOT_DEFINED |
| Docker/WSL/Windows/SSD failure | host/backup alert; avoid overwrite | external encrypted copy and rebuild runbook | boot/service/config check; targets NOT_DEFINED |
| ransomware/repository corruption | isolate host/repository | offline/immutable copy, clean target | integrity + restore test; targets NOT_DEFINED |
| encryption key loss | incident record; no bypass | separately protected recovery key | recovery only if key exists |
| AD/monitoring loss | identity/telemetry alert | platform-specific restore/config backup | controlled validation; targets NOT_DEFINED |

Rollback means stop recovery before replacing evidence, retain original media and follow change approval. No recovery action is executed in Phase 08.
