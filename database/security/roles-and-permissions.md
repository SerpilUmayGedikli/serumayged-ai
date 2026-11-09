# PostgreSQL Roles and Permissions (Planned)

`db_admin`: controlled administration, login only through approved management path. `app_runtime`: LOGIN; application schema SELECT/INSERT/UPDATE/DELETE, no CREATE/ALTER/DROP or superuser. `app_readonly`: LOGIN; SELECT only. `ai_service`: LOGIN; limited AI metadata schema DML, no DDL/admin. `mlops_service`: LOGIN; experiment/model metadata DML, no admin. `backup_operator`: controlled backup execution, no application writes. `migration_operator`: LOGIN only during reviewed migration; schema DDL separate from runtime.

All roles are design examples: no role/account/password is created. Use separate credentials, expiry/rotation, audit trail and least privilege.
