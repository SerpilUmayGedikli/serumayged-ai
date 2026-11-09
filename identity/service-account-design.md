# Service Account Design

Human and service identities are distinct. Credentials live in an approved secret store/local ignored configuration, rotate, cannot perform interactive login unless justified, and never appear in Git.

PostgreSQL roles remain separate from AD users. Any future federation or mapping requires a separately approved identity, privilege and audit review.

| Logical service | Identity decision | Scope / failure / audit |
|---|---|---|
| SGAI-WEB01 | application-local secret unless AD integration is approved | no Domain Admin; failed auth logged without secret |
| SGAI-DB01 | PostgreSQL roles separate from AD users | no automatic mapping; role/login audit |
| SGAI-MON01 | dedicated read-only exporter identity | metrics only; failed scrape/auth alert |
| SGAI-AI01 | non-interactive identity only if needed | narrow metadata scope; rotation/audit |
| SGAI-MLO01 | non-interactive identity only if needed | experiment metadata scope; rotation/audit |
| SGAI-LNX01 | named human/group access, not shared service login | separate sudo/SSH policy; auth audit |
