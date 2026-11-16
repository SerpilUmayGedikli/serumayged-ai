# Planned Prometheus Scrape Targets (PLANNED - not active)

Status: **PLANNED / NOT_RUN**. None of the targets below exists as a deployed service, so none of them is in
`monitoring/config/prometheus.yml`. Listing them there would produce permanently failing targets and a
misleading `up == 0` alert. Add a target to the active configuration only in the change that deploys the service
and puts it on a network Prometheus can reach.

Active targets today (see `docker/compose/monitoring/docker-compose.yml`, profile `minimal`):

| Job | Target | Why it is active |
|---|---|---|
| `prometheus` | `localhost:9090` | Prometheus itself |
| `grafana` | `grafana:3000` | Compose service in the same profile and network (Grafana exposes `/metrics`) |

Planned targets (not active):

| Planned job | Target (placeholder) | Logical server | Missing before activation |
|---|---|---|---|
| `loki` | `loki:3100` | SGAI-MON01 | profile `logging` must be started; Loki config unverified (`loki -verify-config` NOT_RUN) |
| `node_exporter` | `node-exporter:9100` | SGAI-LNX01 / host | no exporter service or image decision; host metrics from Docker Desktop's VM are not the Windows host |
| `postgres_exporter` | `postgres-exporter:9187` | SGAI-DB01 | exporter service; a read-only monitoring role; a network shared by SGAI-DB01 (`sgai_db_net`) and Prometheus (`sgai_mon_net`, currently separate and both `internal`) |
| `cadvisor` | `cadvisor:8080` | Docker host | needs the Docker socket or privileged mounts; deliberately avoided until reviewed (`architecture/monitoring-architecture.md`) |
| `nginx` | `nginx-exporter:9113` or log-based | SGAI-WEB01 | no exporter; `stub_status` not configured in the Nginx design |
| `ai_demo` | `127.0.0.1:<port>` | SGAI-AI01 | demo has no `/metrics`, no bound port |
| `alertmanager` | `alertmanager:9093` | SGAI-MON01 | no Alertmanager service; receivers `NOT_DEFINED` |

Alert rules in `alerts.yml`: `HostUnavailable` (`up == 0`) covers the two active jobs only; `DiskUsageCritical` uses
`node_filesystem_*` metrics that only the planned node exporter would provide and is therefore inert today.
No `alerting:` block exists in `prometheus.yml`, so no alert is sent anywhere; alerts are visible only in the Prometheus UI once it runs.
