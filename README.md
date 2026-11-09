# SERUMAYGED AI Technologies — Enterprise Infrastructure & AI Lab

> Intelligence Beyond Boundaries.

Zero-additional-budget, hybrid enterprise infrastructure and AI engineering laboratory. It is a resource-aware learning and portfolio environment, not a production deployment.

## Principles

- Local hardware, open-source software and genuinely available free resources come first.
- No paid cloud VM, GPU, API, monitoring platform or commercial infrastructure product is required.
- `ad.serumayged.test` is a private test domain; it is never exposed to the public Internet.
- Logical server identities do not imply concurrently running VMs or containers.
- Source, configurations, metrics and documentation are versioned; credentials, datasets and model weights are not.

## Delivery status

**Phases 00–20 are complete as static, offline-validated design and portfolio artifacts.** Nothing in this repository claims a deployed VM, Kubernetes cluster, cloud resource, SOC, data platform or AI runtime. See the [final status](docs/project/final-project-status.md), [final architecture](architecture/final-enterprise-architecture.md), [master tracker](docs/project/master-execution-tracker.md) and [integration validation](docs/testing/final-integration-validation.md).

Central progress, runtime status and candidate roadmap: [project status](docs/project/project-status.md).

## Repository map

| Area | Purpose |
| --- | --- |
| `architecture/` | Design, inventory, policies and ADRs |
| `machine-learning/`, `deep-learning/` | Reproducible project source and plans |
| `datasets/` | Dataset cards and acquisition scripts only |
| `experiments/` | Versioned configs, metrics and run metadata |
| `model-serving/` | FastAPI and container deployment definitions |
| `mlops/` | MLflow, evaluation and registry configuration |
| `notebooks/` | Small, reproducible exploration notebooks |
| `docker/` | Read-only Docker inventory and future Compose isolation conventions |
| `network/` | Fictional network plan, offline validator and read-only inventory tools |
| `web/` | Static SGAI-WEB01 Nginx configuration and read-only checks |
| `database/` | Planned PostgreSQL design, offline validators and examples |
| `identity/` | Planned AD/Samba IAM model and offline validation tools |
| `virtualization/`, `kubernetes/` | VM/cluster designs and static configuration examples |
| `ai/`, `data/` | Synthetic AI/ML and data-platform skeletons; no models or production data |
| `cloud/`, `infrastructure/` | Provider-free hybrid-cloud and IaC planning inputs |
| `security/`, `operations/`, `development/` | Security operations, runbook, shared validation and engineering standards |

## Hardware boundary

Windows 11 host; Intel Core i7-12700H (14 cores / 20 logical processors); 16 GB RAM; RTX 3050 Laptop GPU (4 GB VRAM); 1 TB SSD; WSL2 Ubuntu. Resource profiles are mandatory: [resource-allocation.md](architecture/resource-allocation.md).

## Naming and status

Server names follow `SGAI-<UPPERCASE-ALPHANUMERIC-ROLE><two-digit-number>` (for example, `SGAI-DB01` and `SGAI-K8S01`). “Planned” means an identity exists in the design only. Do not treat a planned logical server as an installed service.

## Safe next implementation step

After review, select one approved, low-resource runtime profile and apply the relevant deployment roadmap with an owner, change window, rollback plan, secrets management, private connectivity, monitoring and backup/restore evidence. Do not start implementation automatically.
