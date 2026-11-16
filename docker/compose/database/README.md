# Planned SGAI-DB01 Compose Design

Static only. It uses pinned `postgres:16.6-alpine`, a dedicated named volume (`sgai_db_data`) and an internal network (`sgai_db_net`), and it has no `ports` section, so PostgreSQL cannot be published to the host.

- **User and capabilities:** runs as the image's non-root `postgres` user (`70:70`) with `cap_drop: ALL`, no added capabilities and `no-new-privileges`. The official entrypoint only needs chown/`gosu` (and therefore capabilities) when it is started as root. See `docs/operations/phase-21.7-db-monitoring-configuration.md` for the evidence and the contingency.
- **Secret:** `POSTGRES_PASSWORD` is required (no default) and must be supplied only in a local ignored `.env` (copy `.env.example`) or an approved secret store.
- **Healthcheck:** `pg_isready` over TCP `127.0.0.1:5432` for the configured user and database.
- **Lifecycle:** `restart: "no"`; the logical server is `SGAI-DB01` (network alias `sgai-db01`, container `sgai-db-postgres`).
- **Read-only root filesystem** is evaluated but not asserted (it would need extra writable mounts that cannot be proven without a runtime test).

Not verified at runtime. Do not run `compose up`, pull, build, down, prune or connect to any existing database without explicit approval.
