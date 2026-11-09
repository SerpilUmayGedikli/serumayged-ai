# Web Logging and Monitoring Design

Nginx will emit access logs with request ID, status, duration and upstream response time plus error logs at `warn`. Avoid logging credentials, authorization headers, request bodies or unnecessary client identifiers. Future log rotation sets bounded retention before service launch.

SGAI-MON01 may later collect Nginx metrics through an approved exporter and logs through Loki; Grafana may show request rate, error rate, availability, latency and healthcheck state. No exporter, Prometheus, Grafana or Loki service exists in Phase 04.
