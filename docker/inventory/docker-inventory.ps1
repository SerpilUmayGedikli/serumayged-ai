[CmdletBinding()]
param([switch]$Json)

$ErrorActionPreference = 'Stop'
function Test-DockerCli { if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { throw 'Docker CLI bulunamadı.' } }
function Invoke-DockerReadOnly([string[]]$Arguments) { & docker @Arguments 2>&1 }
try {
  Test-DockerCli
  $report = [ordered]@{
    server = 'SGAI-LNX01'; timestamp = (Get-Date).ToUniversalTime().ToString('o')
    context = (Invoke-DockerReadOnly @('context','show') | Out-String).Trim()
    version = Invoke-DockerReadOnly @('version','--format','{{json .}}')
    compose_version = (Invoke-DockerReadOnly @('compose','version') | Out-String).Trim()
    containers = Invoke-DockerReadOnly @('ps','-a','--format','{{json .}}')
    images = Invoke-DockerReadOnly @('image','ls','--format','{{json .}}')
    volumes = Invoke-DockerReadOnly @('volume','ls','--format','{{json .}}')
    networks = Invoke-DockerReadOnly @('network','ls','--format','{{json .}}')
    resources = Invoke-DockerReadOnly @('stats','--no-stream','--format','{{json .}}')
  }
  if ($Json) { $report | ConvertTo-Json -Depth 4 } else { $report.GetEnumerator() | ForEach-Object { "`n=== $($_.Key) ==="; $_.Value } }
} catch { Write-Error "Docker read-only inventory başarısız: $($_.Exception.Message)"; exit 2 }
