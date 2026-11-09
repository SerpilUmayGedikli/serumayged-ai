# Planned SGAI-DB01 Compose Design

This is static only. It uses pinned `postgres:16.6-alpine`, a dedicated named volume/network and no `ports:` section; it cannot publish PostgreSQL to the host. `POSTGRES_PASSWORD` must be supplied only in a local ignored `.env` or approved secret store. The official image initialization lifecycle needs writable database storage, therefore read-only root filesystem is evaluated but not asserted here without an integration test.

Do not run `compose up`, pull, build, down, prune or connect to any existing database in Phase 05.
