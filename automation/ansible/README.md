# Ansible Static Design

Inventory hosts are logical placeholders, not reachable targets. Playbooks use only assert/audit behavior. Roles (`common`, `linux_base`, `users_groups`, `ssh_hardening`, `firewall_baseline`, `system_monitoring`, `docker_host`, `nginx`, `postgresql_client`, `backup_client`, `log_agent`, `security_baseline`) are future idempotent role contracts; change tasks must carry `change_required` and are excluded from Phase 09. Run syntax checks only if Ansible is already installed.
