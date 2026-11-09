# Alerting Strategy (Planned)

Thresholds below are laboratory starting points, not universal SLOs. Alertmanager has no receiver integration in Phase 07.

| Alert | Severity | Start condition | Duration | Runbook |
|---|---|---|---|---|
| HostUnavailable | critical | `up == 0` | 5m | verify target/network/config |
| HostMemoryPressure | warning | available memory < 15% | 10m | stop high-resource profile |
| DiskUsageCritical | critical | usage > 90% | 15m | investigate retention; do not prune blindly |
| ContainerRestartLoop | warning | restart increase | 10m | inspect owner-approved logs |
| PostgreSQLUnavailable | critical | DB metric absent | 5m | verify private service/backup plan |
| Nginx5xxSpike | warning | 5xx ratio > 5% | 10m | inspect static/proxy design |
| InferenceLatencyHigh | warning | p95 > planned baseline | 10m | reduce load/model profile |
