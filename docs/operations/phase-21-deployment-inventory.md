# Phase 21 Deployment Inventory

| Service | Logical server | State | Evidence |
|---|---|---|---|
| `sgai-ml-demo` | SGAI-AI01 | HEALTHY | local synthetic training/API handler test |
| `sgai-web-nginx` | SGAI-WEB01 | AWAITING_APPROVAL | Docker resource creation required |
| `sgai-db-postgres` | SGAI-DB01 | AWAITING_APPROVAL | Docker resource creation required |
| monitoring minimal | SGAI-MON01 | BLOCKED_RESOURCE_LIMIT | low available memory; Docker approval also needed |
| backup/restore | SGAI-BKP01 | NOT_RUN | Restic/safe isolated repository approval/tool availability not established |

No Docker service has been deployed by this Phase 21 session.
