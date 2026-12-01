# SERUMAYGED AI Technologies — Enterprise Infrastructure & AI Lab

> Intelligence Beyond Boundaries.

Zero-additional-budget, hybrid enterprise infrastructure and AI engineering laboratory. It is a resource-aware learning and portfolio environment, not a production deployment.

## Principles

- Local hardware, open-source software and genuinely available free resources come first.
- No paid cloud VM, GPU, API, monitoring platform or commercial infrastructure product is required.
- `ad.serumayged.test` is a private test domain; it is never exposed to the public Internet.
- Logical server identities do not imply concurrently running VMs or containers.
- Source, configurations, metrics and documentation are versioned; credentials, datasets and model weights are not.

## About this project

This is a **junior-level portfolio and learning project**, not a production system. It documents how an enterprise-style infrastructure and AI lab *could* be designed and operated on one constrained Windows 11 laptop. The 11 `SGAI-*` server names are **logical identities** used for planning (roles, zones, resource budgets); they are not 11 virtual machines or running servers.

Repository status: visible on GitHub as a **public** repository since 2026-12-01 (default branch `main`; pushed privately first the same day); there is no tagged release, and until that date the repository was local only. Release decisions are tracked in [public repository readiness](docs/project/public-repository-readiness.md).

## Delivery status

**Phases 00–20 are complete as static, offline-validated design and portfolio artifacts. Phase 21 (operational readiness) is in progress: nothing is deployed.** The runs so far are local lab runs, not deployments: a small synthetic scikit-learn demo (local batch run and in-process handler test); Loki on Docker Desktop (Phase 21.23, `RUNTIME_PARTIAL`); the Alloy, Loki and Grafana log pipeline (Phase 21.24, `PIPELINE_PARTIAL`); and a PostgreSQL + Restic disaster-recovery drill (Phase 21.28, `DRILL_PASS`, lab only). Nginx (SGAI-WEB01), a Prometheus scrape run and the identity, alerting and VPN labs have not been run; their Compose files and configurations are `STATICALLY_VALIDATED` (parsed and checked by offline tests), which is **not** the same as tested at runtime. Current status per phase: the [master tracker](docs/project/master-execution-tracker.md). No VM, Kubernetes cluster, cloud resource, SOC or production AI runtime exists.

| Label | Meaning |
|---|---|
| `DESIGNED` / `PLANNED` | written down only |
| `STATICALLY_VALIDATED` | configuration checked by offline tests, never run |
| `READY_FOR_REVIEW` | a human can decide on a first deployment; still needs approval |
| `BLOCKED_RESOURCE_LIMIT` | not startable on this host with the measured free RAM |
| `NOT_RUN` | no runtime evidence |
| `DEPLOYED` | running with evidence - **no service has this status** |

Central, current status of every phase and logical server: [project status](docs/project/project-status.md). Also see the [final status](docs/project/final-project-status.md), [final architecture](architecture/final-enterprise-architecture.md), [master tracker](docs/project/master-execution-tracker.md), [final audit](docs/project/final-audit-report.md) and [deployment readiness matrix](docs/project/deployment-readiness-matrix.md).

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
| `web/` | SGAI-WEB01 Nginx configuration, read-only checks and the static operations portal (`web/nginx/html`) |
| `monitoring/` | Prometheus, Grafana and Loki configuration, provisioning and placeholder dashboards (not running) |
| `backup/`, `automation/` | Backup and DR design; read-only automation audits (no backup or apply has been run) |
| `tests/` | Offline test suite (static checks; no Docker or service is started) |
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

## AI assistance

This project was built with the help of AI coding assistants (Claude models by Anthropic). The owner set the goals, scope and architecture rules, reviewed the results and made every decision; the assistants drafted documents, configurations, scripts and tests. The `Co-Authored-By` lines in the commit history record which assistant model was used for each commit. All runtime claims in this repository rest on recorded evidence, not on the assistants' statements.

## License

[MIT](LICENSE). The licence covers the repository content; it does not change the status of any service (nothing is deployed).
