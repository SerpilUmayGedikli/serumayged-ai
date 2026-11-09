# Role Matrix

| Role | Login | Database/schema access | DML | DDL/admin / superuser | Consumer / audit |
|---|---|---|---|---|---|
| db_admin | controlled | approved databases/all approved schemas | controlled as needed | controlled admin; superuser not a runtime role | DB operations; audited |
| app_runtime | yes | application | SELECT/INSERT/UPDATE/DELETE | no CREATE/ALTER/DROP; never superuser | application service; audit role use |
| app_readonly | yes | application | SELECT only | no DDL/admin/superuser | reporting; audit role use |
| ai_service | yes | ai_experiments, model_registry | limited approved CRUD | no DDL/admin/superuser | SGAI-AI01; audit role use |
| mlops_service | yes | experiment metadata | limited approved CRUD | no DDL/admin/superuser | SGAI-MLO01; audit role use |
| backup_operator | controlled | required catalog only | no application writes | backup execution only; no superuser by default | SGAI-BKP01; backup audit |
| migration_operator | temporary | approved schemas | migration-specific | reviewed CREATE/ALTER/DROP only; no runtime use | CI/change control; migration audit |
