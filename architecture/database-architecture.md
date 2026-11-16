# SGAI-DB01 Database Architecture

SGAI-DB01 is a **PLANNED** PostgreSQL logical server in Database Network VLAN 50 (`10.30.50.10` design address). PostgreSQL is selected for mature SQL, ACID transactions, schemas, JSON support, observability and open-source ecosystem. MySQL/MariaDB are alternatives, but no second database engine is planned.

```mermaid
flowchart LR
 W[Future app/API backend - not SGAI-WEB01] -.->|approved SQL, PLANNED| DB[(SGAI-DB01 PostgreSQL)]
 A[SGAI-AI01] -->|metadata only| DB
 M[SGAI-MLO01] -->|experiment metadata| DB
 MON[SGAI-MON01] -->|read-only metrics| DB
 DB --> B[SGAI-BKP01 planned backup]
```

SGAI-WEB01 is an Nginx reverse proxy and is not a PostgreSQL client; a future application/API backend would be a separate component (ADR-P21-007, approved 2026-11-16). Client access model: containerised clients join a dedicated internal data network (for example `sgai_data_net`) together with PostgreSQL, which needs its own approved integration document before any `external` network is declared; a host-run client (such as SGAI-AI01) may use a loopback-only publication (`127.0.0.1`, never `0.0.0.0`), each time only with explicit approval. Today the Compose design has no client path at all, and it is not changed by this decision.

Web traffic never proxies PostgreSQL through Nginx. Current components are design files only; future components require private network approval, roles, migration review, backup testing and resource scheduling. Scale first through indexes, query tuning, connection pooling and controlled storage; replication is future design only.
