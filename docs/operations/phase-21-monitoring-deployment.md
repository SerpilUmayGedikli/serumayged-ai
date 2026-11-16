# Phase 21.4 — Monitoring Deployment

**Status:** BLOCKED_RESOURCE_LIMIT

The minimal Prometheus + Grafana profile has planned limits of 896 MiB before Docker/runtime overhead. The captured available-memory value (~460 MiB) is insufficient. No image pull, container, metric collection, log export, dashboard or alert was started. Even with sufficient RAM, deployment remains AWAITING_APPROVAL because it creates Docker resources.

**Phase 21.7 update (configuration only):** rule file mounted, placeholder scrape jobs removed (PLANNED list in `monitoring/config/planned-scrape-targets.md`), Grafana admin password required from an untracked `.env`, provisioning and Loki config path fixed, 3-day retention flag added. Status remains `BLOCKED_RESOURCE_LIMIT`; nothing was started. See `phase-21.7-db-monitoring-configuration.md`.
