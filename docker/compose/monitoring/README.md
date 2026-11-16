# Planned SGAI-MON01 Compose Design

Static only; nothing has been started. Profiles: `minimal` = Prometheus + Grafana, `logging` = Loki. All services sit on the internal network `sgai_mon_net` (no host access, nothing published); config files are mounted read-only from `monitoring/`.

- **Secrets:** Grafana needs `GRAFANA_ADMIN_PASSWORD`, which has no default and must come from a local, untracked `.env` (copy `.env.example`, which holds placeholders only). Compose refuses to render the file without it.
- **Scrape scope:** only Prometheus and Grafana are scraped; everything else is PLANNED in `monitoring/config/planned-scrape-targets.md`.
- **Rules:** `monitoring/config/alerts.yml` is mounted at `/etc/prometheus/rules/alerts.yml`, matching `rule_files` in `prometheus.yml`. There is no Alertmanager yet.
- **Grafana provisioning:** `monitoring/provisioning/` (datasource, dashboard provider) and the six placeholder dashboards in `monitoring/dashboards/`.
- **Details, evidence and limits:** `docs/operations/phase-21.7-db-monitoring-configuration.md`.

Do not run `compose up`, pull, build, down or prune without explicit approval, a fresh resource check and a running Docker Desktop engine started by the user.
