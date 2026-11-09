# SGAI-DB01 Database Architecture

SGAI-DB01 is a **PLANNED** PostgreSQL logical server in Database Network VLAN 50 (`10.30.50.10` design address). PostgreSQL is selected for mature SQL, ACID transactions, schemas, JSON support, observability and open-source ecosystem. MySQL/MariaDB are alternatives, but no second database engine is planned.

```mermaid
flowchart LR
 W[SGAI-WEB01 application layer] -->|approved SQL| DB[(SGAI-DB01 PostgreSQL)]
 A[SGAI-AI01] -->|metadata only| DB
 M[SGAI-MLO01] -->|experiment metadata| DB
 MON[SGAI-MON01] -->|read-only metrics| DB
 DB --> B[SGAI-BKP01 planned backup]
```

Web traffic never proxies PostgreSQL through Nginx. Current components are design files only; future components require private network approval, roles, migration review, backup testing and resource scheduling. Scale first through indexes, query tuning, connection pooling and controlled storage; replication is future design only.
