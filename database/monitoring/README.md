# Monitoring Design

Queries in `queries/` are read-only design examples and must not be executed against an existing database in this phase. Future PostgreSQL Exporter uses a separate least-privilege role and private SGAI-MON01 path. Monitor connection/session count, size, cache hit, locks, slow query indicators, transactions and backup age without exposing an endpoint publicly.
