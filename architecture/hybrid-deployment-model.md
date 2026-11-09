# Hybrid Deployment Model

Local Windows + WSL2 is the required platform. Docker containers host lightweight services; Python virtual environments separate training, evaluation and inference. The identity/network lab requires a deliberately isolated VM network and is deferred until resource capacity allows. Proxmox is a future separate-host phase and must not be installed into WSL.

SGAI-CLD01 is optional. Before use, verify current provider terms, regional availability, quota, public-IP/DNS rules and shutdown/reclaim conditions. Treat it as ephemeral: store configuration in Git, rotate keys on retirement, and test backups without making it the only copy.
