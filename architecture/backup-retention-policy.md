# Backup Retention and RPO/RTO (Design Targets)

| Asset | Proposed retention | Design RPO / RTO |
|---|---|---|
| PostgreSQL metadata | 7 daily, 4 weekly, 3 monthly | NOT_DEFINED until restore test |
| Web/Compose/config | versioned Git + encrypted copy | 24h / NOT_DEFINED |
| Linux/IAM config | approved encrypted config export | 24h / NOT_DEFINED |
| Monitoring config | Git + encrypted copy | 24h / NOT_DEFINED |
| AI metadata | versioned config/metrics | 24h / NOT_DEFINED |
| datasets/model artifacts | source/checksum + approved storage | NOT_DEFINED / NOT_DEFINED |

Values are starting design assumptions, not achieved service levels. Retention must fit measured storage capacity; backups and monitoring data have separate policies.
