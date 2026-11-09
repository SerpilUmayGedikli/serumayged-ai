# Resource Allocation and Scheduling Policy

The 16 GB host must remain responsive. Keep a practical reserve for Windows and browser/editor use; cap WSL and each service before real deployment. The RTX 3050’s 4 GB VRAM supports small inference and demonstration training only.

| Profile | May run together | Stop first | Guardrails |
| --- | --- | --- | --- |
| Infrastructure development | Git, Bash, one small web service | monitoring stack, AI jobs, VMs | WSL 2–4 GB target |
| Database and monitoring | PostgreSQL + Prometheus/Grafana/Loki | AI jobs, Windows Server VM, k3s | 3–5 GB combined; short Loki retention |
| Windows Server | one DC VM and host tools | Docker stacks, AI jobs, k3s | 3–4 GB VM; isolated network |
| AI training | one Python env, one experiment | Docker stack, VMs, k3s, model server | batch size/precision constrained; monitor VRAM/thermals |
| Model serving | one quantized small model + FastAPI | training, VMs, most observability services | target <3 GB VRAM; CPU fallback required |
| Kubernetes | a minimal single-node k3s lab | AI jobs, Windows Server VM, DB/monitoring stack | 2–4 GB; destroy/stop after exercise |

SSD policy: retain no large raw dataset or model checkpoint in Git; keep experiment outputs small; prune disposable container images only after confirming they are not needed. Thermal/power policy: run long training on AC power, observe temperature/throttling, and stop on instability.

Profile transitions must be recorded with active services, RAM/VRAM observation and stop actions in `experiments/` or an operations log.
