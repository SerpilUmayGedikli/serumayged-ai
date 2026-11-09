$root=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$compose=Join-Path $root 'docker/compose/database/docker-compose.yml'
if(!(Test-Path $compose)){Write-Error 'Missing Compose design';exit 2}
Write-Output 'PLANNED only: no PostgreSQL connection attempted.'
if((Get-Command python -ErrorAction SilentlyContinue)){& python (Join-Path $root 'database/tools/validate_database_design.py');exit $LASTEXITCODE}
Write-Error 'Python unavailable for offline validator';exit 2
