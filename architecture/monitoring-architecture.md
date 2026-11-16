# SGAI-MON01 Monitoring Architecture (Planned)

SGAI-MON01 is a planned observability service in Server VLAN 20 (`10.30.20.0/24`), planned DNS/IP `sgai-mon01.ad.serumayged.test` / `10.30.20.12`. It is not deployed. Prometheus collects private metrics; Grafana presents dashboards; Loki stores bounded logs; Grafana Alloy is the future collector (preferred over Promtail for future compatibility); Alertmanager holds placeholder-only routing.

Monitoring identities are separate from administrators. Exporters are private, least-privilege and never public. Prometheus, Grafana and Loki are localhost/private-network only in a future deployment. Failure: preserve configuration, alert locally when available, and recover from versioned config plus bounded data; no monitoring claim is made without a running stack.

Metrics plan: node exporter (CPU/load/RAM/swap/disk/I/O/network/uptime), Windows exporter future-only, cAdvisor future-only (Docker socket is privileged; avoid it until reviewed), PostgreSQL exporter read-only, Blackbox placeholder probes only, and AI/MLOps request latency/error/queue/model/dataset/training metrics. GPU metrics are future-only: validate RTX 3050/DCGM compatibility first; otherwise consider a controlled `nvidia-smi` read-only collector.

## Compose scope (Phase 21.7, static)

The Compose design (`docker/compose/monitoring/docker-compose.yml`) covers Prometheus and Grafana (profile `minimal`) and Loki (profile `logging`) on the internal network `sgai_mon_net`. Active scrape targets are limited to Prometheus and Grafana; exporters, Alloy, Alertmanager and a UI access path are PLANNED (`monitoring/config/planned-scrape-targets.md`). Grafana's admin password must come from an untracked `.env`. Details and limits: `docs/operations/phase-21.7-db-monitoring-configuration.md`. Status: `STATICALLY_VALIDATED` configuration, `NOT_RUN` at runtime, not deployed.
