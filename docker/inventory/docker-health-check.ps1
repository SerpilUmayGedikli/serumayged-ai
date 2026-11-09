[CmdletBinding()]
param([switch]$Json)
$ErrorActionPreference = 'Stop'
try {
  if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { throw 'Docker CLI bulunamadı.' }
  $context = (& docker context show 2>&1 | Out-String).Trim()
  $version = (& docker version --format '{{json .}}' 2>&1 | Out-String).Trim()
  $ok = $LASTEXITCODE -eq 0
  $result = [ordered]@{ server='SGAI-LNX01'; context=$context; engine_reachable=$ok; version=$version; action='read-only'; status=if($ok){'ok'}else{'warning'} }
  if ($Json) { $result | ConvertTo-Json -Compress } else { $result.GetEnumerator() | ForEach-Object { "$($_.Key): $($_.Value)" } }
  if (-not $ok) { exit 1 }
} catch { Write-Error "Docker health check başarısız: $($_.Exception.Message)"; exit 2 }
