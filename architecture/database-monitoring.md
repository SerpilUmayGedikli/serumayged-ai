# Database Monitoring Design

Future SGAI-MON01 may obtain connection count (active/idle), database/table/index size, index usage, cache hit, query duration/slow-query indicator, transactions, deadlocks, lock waits, disk capacity estimate and backup age through a dedicated least-privilege exporter role. Prometheus/Grafana integration is planned; exporter endpoint is not public. Replication lag/status is future-only because replication is not deployed. Thresholds are **NOT_DEFINED** until baseline measurements exist.
