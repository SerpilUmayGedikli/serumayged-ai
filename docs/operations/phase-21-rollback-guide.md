# Phase 21 Rollback Guide

## Deployed local ML demo

The batch process exits after artifact creation; no service remains running. To remove generated artifacts, first verify the exact repository path is `ai/phase-21-demo/artifacts/` and that it contains only synthetic demo files. Do not use broad cleanup commands.

## Awaiting Docker services

No rollback is needed because no Docker resources were created. If an approved future deployment creates a named `sgai-*` service, use the exact compose `stop` command recorded in `operations/phase-21/service-registry.json`; never use prune, wildcard removal or volume deletion without a scoped approval.

## SGAI-WEB01 (nginx and portal)

Status: procedure **written only** (Phase 21.17). SGAI-WEB01 has never been deployed, so none of these commands has been run and none is verified. Run them in Windows PowerShell from the repository root, one at a time, only after an approved deployment exists.

Scope: Compose file `docker/compose/web/docker-compose.yml`, project `sgai-web-lab`, service `nginx`, container `sgai-web-nginx`, network `sgai_web_net`, host port `127.0.0.1:8088`, image `nginx:1.27.5-alpine`. The service has no volume; its configuration and content are read-only bind mounts of `web/nginx/`.

### Safety limits

- Never use `docker compose down -v`, `docker volume prune`, `docker system prune`, `docker network prune`, `docker container prune` or `docker image prune`.
- Never run a command without `-f docker/compose/web/docker-compose.yml`, and no general clean-up that affects all Compose projects.
- Never stop or remove containers, networks or volumes of other projects; remove only the names listed under "Scope".
- Never touch Supabase or fitlog resources (containers, volumes, networks or ports `54321`-`54327`).

### Before the deployment (needed for the comparison in step 8)

Save a read-only inventory outside the repository: `docker ps -a --format "{{.Names}}"`, `docker network ls --format "{{.Name}}"`, `docker volume ls --format "{{.Name}}"` and the listening ports (`Get-NetTCPConnection -State Listen`).

### Rollback steps

1. **Save the logs outside the repository.** The image sends Nginx logs to the container output, which is lost when the container is removed:
   `New-Item -ItemType Directory -Force "$env:USERPROFILE\sgai-rollback-logs" | Out-Null`
   `docker compose -f docker/compose/web/docker-compose.yml logs --no-color --timestamps nginx | Out-File -Encoding utf8 "$env:USERPROFILE\sgai-rollback-logs\sgai-web01-20261117-1500.log"`
   (example file name: `sgai-web01-<yyyyMMdd-HHmm>.log`). Never write logs into the repository.
2. **Use only this Compose file:** every command below starts with `docker compose -f docker/compose/web/docker-compose.yml`.
3. **Stop only the WEB01 service:** `docker compose -f docker/compose/web/docker-compose.yml stop nginx`. The container and network remain; this is the default rollback.
4. **Check the ports:** `Get-NetTCPConnection -State Listen -LocalPort 8088 -ErrorAction SilentlyContinue` must return nothing. The protected ports `54321`, `54322`, `54323`, `54324`, `54327` must show the same state as in the pre-deployment inventory.
5. **Remove the container and network only with separate, explicit approval:** `docker compose -f docker/compose/web/docker-compose.yml down` with **no `-v`**, no `--rmi` and no `--remove-orphans`. For this project it removes `sgai-web-nginx` and `sgai_web_net` only.
6. **Keep the image by default.** Remove `nginx:1.27.5-alpine` only with separate approval, by its exact name (`docker image rm nginx:1.27.5-alpine`), and only after `docker ps -a --filter "ancestor=nginx:1.27.5-alpine"` lists no container.
7. **Verify the removal** (after step 5): `docker ps -a --filter "name=^sgai-web-nginx$"` and `docker network ls --filter "name=^sgai_web_net$"` list nothing; `docker image ls nginx:1.27.5-alpine` still lists the image unless step 6 was approved.
8. **Post-rollback checks:** port `8088` not listening; `docker compose -f docker/compose/web/docker-compose.yml ps -a` shows the service stopped (after step 3) or absent (after step 5); the log file from step 1 exists and is not empty; the container, network and volume lists match the pre-deployment inventory except for the removed `sgai-*` names; Supabase/fitlog containers and ports unchanged.
9. **Configuration rollback through Git:** only after reviewing the change (`git log` and `git diff` for `web/nginx/` and `docker/compose/web/`) and with the user's approval, revert the specific commit with `git revert <commit>`. Never `git reset --hard`, `git clean` or `git checkout -- .`. The mounts are read-only, so the container cannot change these files.

Restarting after a stop (`docker compose -f docker/compose/web/docker-compose.yml start nginx`) needs the same approval as a deployment.
