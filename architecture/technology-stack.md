# Technology Stack

| Domain | Baseline | Notes |
| --- | --- | --- |
| Host/Linux | Windows 11, WSL2 Ubuntu, Bash, Git, Python, Ansible | local-first |
| Containers | Docker Compose using one selected installation path | inspect Docker Desktop/WSL integration first |
| Enterprise | Nginx, PostgreSQL/MySQL, Samba AD/OpenLDAP, FreeRADIUS, WireGuard, Postfix/Dovecot | later services, each separately justified |
| Virtualization/storage | Proxmox (separate hardware only), OPNsense, ZFS/NFS | only on suitable separate environment; no hypervisor selected (ADR-P21-004) |
| Backup | Restic (primary candidate); BorgBackup and Proxmox Backup Server evaluated alternatives only | later; nothing installed (ADR-P21-002) |
| Observability | Prometheus, Grafana, Loki | self-hosted, capped retention |
| Orchestration | k3s | minimal, educational single-node profile |
| AI/ML | PyTorch, torchvision, scikit-learn, Transformers, Qdrant, MLflow, FastAPI | isolated environments; small datasets/models |
| Inference | Ollama or vLLM only where supported | select after hardware compatibility check; CPU fallback |

All listed components are open source or have a local/open-source baseline. Any optional paid tier is excluded from the required architecture.
