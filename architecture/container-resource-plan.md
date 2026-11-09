# Container Resource Plan

All values are planning estimates, not measured reservations or deployment approval. Docker Desktop currently reports about 7.6 GiB usable memory; the Windows host has 16 GB RAM and an RTX 3050 Laptop GPU with 4 GB VRAM. GPU access is never assumed.

| Logical placement | Future service | Estimate | Stop before starting | Notes |
| --- | --- | --- | --- | --- |
| SGAI-WEB01 | Nginx | 128–256 MiB | AI, monitoring stack, VM labs | Start alone first; no public ports by default |
| SGAI-DB01 | PostgreSQL | 512 MiB–1.5 GiB | AI training, k3s, VM lab | Persistent data needs approved backup plan |
| SGAI-MON01 | Prometheus + Grafana | 1–2 GiB | AI, DB-heavy and VM labs | Set short retention before deployment |
| SGAI-AI01 | local inference | 2–6 GiB RAM; GPU unknown | all nonessential stacks | 4 GB VRAM permits only small/quantized experiments |
| SGAI-MLO01 | MLflow/evaluation | 512 MiB–1 GiB | AI training, k3s | Artifacts stay outside Git |

These are logical service placements, not separately running servers. Start only one low-resource service first. Monitoring and heavy AI workloads run sequentially. Stop AI training/model serving before database+monitoring or Kubernetes profiles; preserve Windows host responsiveness, thermal limits and SSD capacity.

Existing non-SERUMAYGED containers consume their own resources and must not be stopped or changed by this project.
