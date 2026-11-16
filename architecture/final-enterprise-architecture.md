# Final Enterprise Architecture — Static Integration

## Integration chain

`Enterprise Architecture → Linux/Windows → Network → Virtualization → Docker → Kubernetes → Database → IAM → Security → Monitoring → Backup → Automation → Cloud → Data Engineering → AI/ML → MLOps → Operations Portal`

Every link is represented as documented architecture, example configuration or offline validator. No link is evidence of a running service unless a phase report explicitly says so.

## Logical identities

SGAI-LNX01, SGAI-WEB01, SGAI-DB01, SGAI-MON01, SGAI-DC01, SGAI-NET01, SGAI-BKP01, SGAI-AI01, SGAI-MLO01, SGAI-CLD01 and SGAI-K8S01 retain the statuses in `docs/project/project-status.md`. The inventory has 11 logical servers and 2 logical roles (ADR-P21-008): SGAI-SEC01 (security management/documentation, not a deployed SOC) and SGAI-AUTO01 (automation control node), both currently executed from SGAI-LNX01's WSL2 Ubuntu.

## Cross-cutting decisions

- Private design domain: `ad.serumayged.test`; fictional network space: `10.30.0.0/16`.
- One Docker Engine and 16 GB/4 GB VRAM resource boundary; heavy profiles are sequential.
- Secrets, private keys, model weights, production dumps and live telemetry are excluded from Git.
- Deployment requires individual approval, owner, capacity check, change plan, rollback, monitoring and restore evidence.
