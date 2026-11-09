[CmdletBinding()] param([ValidateSet('inventory','json','http','dns','port','test')][string]$Mode='inventory',[string]$Target)
$root=Split-Path $PSScriptRoot -Parent; $config=Join-Path $root 'nginx/nginx.conf'; $nginx=Get-Command nginx -ErrorAction SilentlyContinue
switch($Mode){
 'inventory' { [pscustomobject]@{server='SGAI-WEB01';mode='read-only';config_present=(Test-Path $config);nginx_installed=[bool]$nginx} | Format-List }
 'json' { [pscustomobject]@{server='SGAI-WEB01';mode='read-only';config_present=(Test-Path $config);nginx_installed=[bool]$nginx} | ConvertTo-Json -Compress }
 'test' { if(!$nginx){Write-Error 'nginx binary unavailable; nginx -t was not run.';exit 2}; & nginx -t -c $config }
 'http' { if(!$Target){throw 'Target URL required'}; Invoke-WebRequest -Uri $Target -Method Head -TimeoutSec 5 | Select-Object StatusCode,Headers }
 'dns' { if(!$Target){throw 'Target name required'}; Resolve-DnsName $Target }
 'port' { if(!$Target){throw 'Target port required'}; Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object LocalPort -eq [int]$Target }
}
