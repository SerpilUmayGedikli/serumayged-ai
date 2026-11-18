#requires -Version 5.1
# SGAI laboratuvar ortak yardımcıları (PowerShell 5.1 uyumlu).
# Kural: gizli değerler asla ekrana, rapora, loga veya depoya yazılmaz.
# Bu dosya yalnızca fonksiyon tanımlar; doğrudan bir işlem yapmaz.

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$script:SgaiProjectPrefix = 'sgai-lab-'
$script:SgaiSecretRootName = 'sgai-lab'

function Get-SgaiRepoRoot {
    # Bu dosya labs/_common/ altında; depo kökü iki üst dizin.
    $here = Split-Path -Parent $MyInvocation.MyCommand.Path
    return (Resolve-Path (Join-Path $here '..\..')).Path
}

function Get-SgaiLabDirectory {
    param([Parameter(Mandatory)][string]$LabId)
    return (Join-Path (Get-SgaiRepoRoot) (Join-Path 'labs' $LabId))
}

function Get-SgaiLabComposeFile {
    param([Parameter(Mandatory)][string]$LabId)
    return (Join-Path (Get-SgaiLabDirectory -LabId $LabId) 'docker-compose.yml')
}

function Get-SgaiProjectName {
    param([Parameter(Mandatory)][string]$LabId)
    return ($script:SgaiProjectPrefix + $LabId)
}

function Get-SgaiFreeMemoryMiB {
    return [int][math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1KB)
}

function Assert-SgaiRam {
    param([int]$MinMiB = 1536)
    $samples = @()
    for ($i = 0; $i -lt 4; $i++) {
        $samples += Get-SgaiFreeMemoryMiB
        if ($i -lt 3) { Start-Sleep -Seconds 5 }
    }
    $min = ($samples | Measure-Object -Minimum).Minimum
    Write-Output ("RAM samples MiB: " + ($samples -join ', ') + " | min " + $min)
    if ($min -lt $MinMiB) {
        throw "Boş RAM en düşük ölçümde $min MiB; eşik $MinMiB MiB. Laboratuvar başlatılmadı."
    }
    return $min
}

function Get-SgaiSecretDir {
    param([Parameter(Mandatory)][string]$LabId)
    return (Join-Path $env:TEMP (Join-Path $script:SgaiSecretRootName $LabId))
}

function Initialize-SgaiLabSecrets {
    # Names: her biri için <ad-küçük-harf>.env dosyası; içerik "<AD>=<32 hex>". Değerler yazdırılmaz.
    param(
        [Parameter(Mandatory)][string]$LabId,
        [Parameter(Mandatory)][string[]]$Names
    )
    $dir = Get-SgaiSecretDir -LabId $LabId
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    foreach ($name in $Names) {
        $value = [guid]::NewGuid().ToString('N')
        $file = Join-Path $dir (($name.ToLowerInvariant()) + '.env')
        Set-Content -Path $file -Value ("{0}={1}" -f $name, $value) -Encoding ascii
    }
    $env:SGAI_LAB_SECRET_DIR = $dir
    return $dir
}

function Get-SgaiLabSecret {
    # Yalnızca betik içi kullanım; çağıran değeri yazdırmamalıdır.
    param(
        [Parameter(Mandatory)][string]$LabId,
        [Parameter(Mandatory)][string]$Name
    )
    $file = Join-Path (Get-SgaiSecretDir -LabId $LabId) (($Name.ToLowerInvariant()) + '.env')
    if (-not (Test-Path $file)) { throw "Gizli dosya yok: $Name" }
    $line = Get-Content -Path $file -Encoding ascii | Select-Object -First 1
    return $line.Substring($line.IndexOf('=') + 1)
}

function Remove-SgaiLabSecrets {
    param([Parameter(Mandatory)][string]$LabId)
    $dir = Get-SgaiSecretDir -LabId $LabId
    if (Test-Path $dir) { Remove-Item -Recurse -Force -Path $dir }
    Remove-Item Env:SGAI_LAB_SECRET_DIR -ErrorAction SilentlyContinue
}

function Assert-SgaiNoLabResidue {
    param([Parameter(Mandatory)][string]$LabId)
    $project = Get-SgaiProjectName -LabId $LabId
    $label = "com.docker.compose.project=$project"
    $found = @()
    $found += @(docker ps -a --filter "label=$label" --format '{{.Names}}')
    $found += @(docker volume ls --filter "label=$label" --format '{{.Name}}')
    $found += @(docker network ls --filter "label=$label" --format '{{.Name}}')
    $found = @($found | Where-Object { $_ })
    if ($found.Count -gt 0) {
        throw "Önceki laboratuvar kalıntısı var ($project): $($found -join ', ')"
    }
}

function Invoke-SgaiLabCompose {
    param(
        [Parameter(Mandatory)][string]$LabId,
        [Parameter(Mandatory)][string[]]$Args
    )
    $project = Get-SgaiProjectName -LabId $LabId
    $file = Get-SgaiLabComposeFile -LabId $LabId
    & docker compose -p $project -f $file @Args
    if ($LASTEXITCODE -ne 0) { throw "docker compose başarısız: $($Args -join ' ')" }
}

function Invoke-SgaiLabDown {
    # Bu fonksiyon, standartta tanımlı tek izinli temizlik komutudur.
    param([Parameter(Mandatory)][string]$LabId)
    try {
        Invoke-SgaiLabCompose -LabId $LabId -Args @('down', '-v', '--remove-orphans')
    }
    finally {
        Remove-SgaiLabSecrets -LabId $LabId
    }
}

$script:SgaiLabResults = New-Object System.Collections.Generic.List[object]

function Write-SgaiLabResult {
    param(
        [Parameter(Mandatory)][string]$Scenario,
        [Parameter(Mandatory)][bool]$Pass,
        [string]$Detail = ''
    )
    $state = if ($Pass) { 'PASS' } else { 'FAIL' }
    Write-Output ("{0} {1} - {2}" -f $state, $Scenario, $Detail)
    $record = [pscustomobject]@{ Scenario = $Scenario; Pass = $Pass; Detail = $Detail }
    $script:SgaiLabResults.Add($record)
}

function Complete-SgaiLabTest {
    $total = $script:SgaiLabResults.Count
    $failed = @($script:SgaiLabResults | Where-Object { -not $_.Pass })
    Write-Output ("SUMMARY {0}/{1} PASS" -f ($total - $failed.Count), $total)
    if ($failed.Count -gt 0) { return 1 }
    return 0
}
