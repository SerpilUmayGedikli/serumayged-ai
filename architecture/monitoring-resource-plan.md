# Monitoring Resource Profiles (Estimates)

| Profile | Components | RAM / CPU estimate | Retention | Start / stop priority |
|---|---|---|---|---|
| A Minimal | Prometheus, Grafana | 0.8–1.2 GiB / 0.5 CPU | 3d metrics | first / stop before AI |
| B Logging | Loki, Alloy | 0.7–1.2 GiB / 0.5 CPU | 1d logs | after A / stop before AI |
| C Infrastructure | node exporter, cAdvisor reviewed | <0.3 GiB / 0.25 CPU | follows A | after A / stop early |
| D Database | PostgreSQL exporter | <0.1 GiB / 0.1 CPU | follows A | only with DB profile |
| E Full Lab | all approved components | 2.5–4 GiB / 1.5 CPU | capped | never alongside AI training/model serving |

Docker has about 7.6 GiB usable RAM. Full Lab is conditional and must stop AI, Kubernetes and nonessential services first. Retention, volumes and backup remain configuration-only.
