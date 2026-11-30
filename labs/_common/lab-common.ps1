#requires -Version 5.1
# SGAI laboratuvar ortak yardımcıları (PowerShell 5.1 uyumlu).
# Kural: gizli değerler asla ekrana, rapora, loga veya depoya yazılmaz.
# Bu dosya fonksiyon tanımlar; yüklenirken yalnızca bu PowerShell sürecinin boru kodlamasını ayarlar (aşağıda).

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$script:SgaiProjectPrefix = 'sgai-lab-'
$script:SgaiSecretRootName = 'sgai-lab'
# Bu dosyanın dizini (labs/_common), dosya dot-source edilirken saklanır. Fonksiyon içinde
# $MyInvocation.MyCommand bir FunctionInfo'dur ve Path özelliği yoktur (StrictMode'da hata verir).
$script:SgaiCommonDir = $PSScriptRoot

# Windows PowerShell 5.1, yerel programlara (docker exec -i) boru ile gönderilen metnin başına
# [Console]::InputEncoding önsözünü (UTF-8 konsolda BOM: EF BB BF) yazar ve varsayılan $OutputEncoding
# us-ascii olduğu için ASCII dışı karakterleri '?' yapar. Bu, LDIF'in ilk satırını bozuyordu (Faz 21.30 Bölüm B).
# Ayar yalnızca laboratuvar betiğini çalıştıran PowerShell sürecini etkiler. Sondaki CRLF kalır; konteyner
# tarafındaki betikler gelen metindeki CR karakterini kendileri temizler: tr -d '\015'. PowerShell 5.1,
# yerel programa giden argümanlardaki çift tırnakları sildiği için sekizlik kod tek tırnak içinde verilir.
$script:SgaiUtf8NoBom = New-Object System.Text.UTF8Encoding $false
$global:OutputEncoding = $script:SgaiUtf8NoBom
try { [Console]::InputEncoding = $script:SgaiUtf8NoBom } catch { Write-Warning "Console.InputEncoding ayarlanamadı: $($_.Exception.Message)" }

function ConvertTo-SgaiNativeArgument {
    # Windows PowerShell 5.1, yerel programa (docker.exe) giden argümandaki çift tırnakları kaçışlamadan iletir;
    # program tarafında tırnaklar kaybolur ("(uid=x)" kabukta sözdizimi hatası olur, "\r" -> r). Burada her çift
    # tırnak ve hemen önündeki ters eğik çizgiler Windows komut satırı kurallarına göre kaçışlanır.
    # PowerShell 7.3+ 'Standard' argüman aktarımında bu gerekmez; değer değiştirilmeden döner.
    param([Parameter(Mandatory)][AllowEmptyString()][string]$Value)
    $standard = (Get-Variable -Name PSNativeCommandArgumentPassing -ValueOnly -ErrorAction SilentlyContinue) -eq 'Standard'
    if ($standard) { return $Value }
    return ($Value -replace '(\\*)"', '$1$1\"')
}

function Get-SgaiRepoRoot {
    # Bu dosya labs/_common/ altında; depo kökü iki üst dizin.
    return (Resolve-Path (Join-Path $script:SgaiCommonDir '..\..')).Path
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

function Get-SgaiLabResidue {
    # Bu laboratuvar projesinin etiketini taşıyan konteyner, volume ve network adları (salt okunur sorgu).
    param([Parameter(Mandatory)][string]$LabId)
    $project = Get-SgaiProjectName -LabId $LabId
    $label = "com.docker.compose.project=$project"
    $found = @()
    $found += @(docker ps -a --filter "label=$label" --format '{{.Names}}')
    $found += @(docker volume ls --filter "label=$label" --format '{{.Name}}')
    $found += @(docker network ls --filter "label=$label" --format '{{.Name}}')
    return @($found | Where-Object { $_ })
}

function Assert-SgaiNoLabResidue {
    param([Parameter(Mandatory)][string]$LabId)
    $found = @(Get-SgaiLabResidue -LabId $LabId)
    if ($found.Count -gt 0) {
        throw "Önceki laboratuvar kalıntısı var ($(Get-SgaiProjectName -LabId $LabId)): $($found -join ', ')"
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
        # Laboratuvar hiç kurulmadıysa (ör. RAM kapısında durduysa) silinecek kaynak yoktur; compose down,
        # henüz üretilmemiş env_file dosyalarını arayıp hata verir ve asıl hatayı gizler. Bu durumda atlanır.
        if (@(Get-SgaiLabResidue -LabId $LabId).Count -eq 0) {
            Write-Output "down: no resources of $(Get-SgaiProjectName -LabId $LabId); compose down skipped"
            return
        }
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
