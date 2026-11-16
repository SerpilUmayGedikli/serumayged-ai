# Phase 21.3 — Database Deployment

**Status:** AWAITING_APPROVAL

The PostgreSQL Compose design uses an internal network, named project volume, health check and resource limit. Creating an image/container/network/volume needs explicit approval. No database, role, schema, query, backup or migration was executed; no existing PostgreSQL/fitlog data was contacted.

**Phase 21.7 update (configuration only):** the Compose design now runs PostgreSQL as uid 70 with `cap_drop: ALL` and no added capabilities, has a TCP `pg_isready` healthcheck and `restart: "no"`. Status remains `AWAITING_APPROVAL` / `BLOCKED_RESOURCE_LIMIT`; nothing was started. See `phase-21.7-db-monitoring-configuration.md`.
