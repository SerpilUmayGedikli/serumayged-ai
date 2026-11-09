# SERUMAYGED AI Docker Tools

This directory contains read-only inventory and health tools plus future Compose isolation conventions. Run PowerShell tools in Windows PowerShell and Bash tools inside Ubuntu/WSL. None uses `run`, `pull`, `build`, `compose up/down`, prune, remove, start, stop, restart or Docker daemon configuration commands.

```powershell
pwsh -File .\docker\inventory\docker-inventory.ps1
pwsh -File .\docker\inventory\docker-health-check.ps1 -Json
```

```bash
bash docker/inventory/docker-inventory.sh --json
bash docker/inventory/docker-health-check.sh
```

Future Compose project name: `sgai-<service>-dev` (for example `sgai-web-dev`). Future named resources: `sgai_<service>_net` and `sgai_<service>_data`. Never use `fitlog`, `supabase_*`, or any external project's network/volume names.
