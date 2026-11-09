# Logging Architecture (Planned)

Grafana Alloy is the preferred future collector; Promtail is not selected for new design because its maintenance trajectory requires migration planning. Sources: Linux journal/system/auth, Nginx access/error, PostgreSQL, Docker, AI/MLOps and identity audit logs. Use UTC RFC3339 timestamps, severity, source/service/environment labels and structured JSON where applications support it.

Never log passwords, tokens, API keys, session IDs, request bodies or unnecessary personal data. Apply masking before collection, least-privilege read access, bounded rotation/retention and private Loki access. Collector/storage failure is logged locally with bounded disk use; no real logs are exported in this phase.
