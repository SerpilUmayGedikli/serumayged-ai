# Phase 21 Known Issues

1. This session cannot access WSL (`Wsl/E_ACCESSDENIED`) or Windows CIM facts; these are environment restrictions, not a platform health result.
2. Docker client/Compose are visible, but Docker server/container/network/volume inventory was not returned. Do not deploy until a visible read-only inventory is available.
3. Available memory measured at approximately 460 MiB, below the planned monitoring minimum; monitoring is blocked.
4. Web and database Compose deployment require explicit approval because they may pull images and create containers/networks/volumes/port bindings.
5. The FastAPI demo was handler-tested only. Binding Uvicorn to localhost is not performed because it would open a host port and needs approval.
