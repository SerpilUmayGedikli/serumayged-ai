# Automation Security

Use Ansible Vault/secret references only in a future approved workflow; no vault password/key exists here. Least-privilege service accounts, per-environment inventory, SSH key protection, rotation/redaction and audit logs are required. Check mode is useful but not a universal safety guarantee. Never use Domain Admin/PostgreSQL superuser as automation credentials.
