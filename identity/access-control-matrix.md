# Access Control Matrix

| Group | Planned resource scope | Excluded |
|---|---|---|
| GG_AI_Engineers | AI research systems | DB administration |
| GG_Infrastructure_Admins | approved infrastructure administration | Domain Admin by default |
| GG_Network_Operators | approved network operations | directory-wide changes |
| GG_DevOps_Engineers | CI/CD and approved services | DB superuser |
| GG_Database_Readers | reporting SELECT scope | DDL/DML |
| GG_Database_Operators | approved DB operations | application runtime identity |
| GG_Web_Operators | web configuration operations | database access |
| GG_Monitoring_Readers | dashboards | monitoring configuration |
