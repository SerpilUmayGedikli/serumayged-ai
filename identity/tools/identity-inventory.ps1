param([switch]$Online)
if($Online){Write-Error 'Online AD inventory is intentionally disabled in Phase 06.';exit 2}
[pscustomobject]@{mode='offline';domain='ad.serumayged.test';netbios='SERUMAYGED';dc='SGAI-DC01';state='PLANNED'} | ConvertTo-Json
