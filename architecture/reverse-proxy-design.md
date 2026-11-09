# Reverse Proxy Design

Reverse proxy routes client requests, forwards selected headers/request bodies to an approved backend, returns the backend response, applies TLS termination/timeouts/error handling, and records access metadata. Future load balancing is only considered when multiple approved application replicas exist.

| Logical target | Planned exposure | Phase 04 state |
|---|---|---|
| SGAI-WEB01 static content | `web` internal name | static design only |
| SGAI-AI01 inference API | authenticated internal access | placeholder; no upstream |
| SGAI-MLO01 MLflow | Management/VPN only | placeholder; never public default |
| SGAI-MON01 dashboard | Management/VPN only | placeholder; never public default |
| SGAI-DB01 PostgreSQL | no Nginx/public HTTP | not an upstream |

`app`/`api` blocks return 503 until backend ownership, private address, authentication, healthcheck, firewall rule and logging policy are reviewed. Future proxy headers must use the supplied snippet; do not accept arbitrary client `X-Forwarded-*` values as trusted identity.
