#requires -Version 5.1
# SGAI-MON01 alarm zinciri laboratuvarı çalıştırıcısı.
# Kullanım: powershell -ExecutionPolicy Bypass -File labs/mon01-alerting/run.ps1 -Mode up|test|down|all
# Gizli değerler ekrana, rapora veya depoya yazılmaz. Host'a port yayını yok.

[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('up', 'test', 'down', 'all')][string]$Mode
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '..\_common\lab-common.ps1')

$LabId = 'mon01-alerting'
$ToolImage = 'prom/prometheus:v3.2.1'
$AmImage = 'prom/alertmanager:v0.35.0'

function Get-LabContainerId {
    param([Parameter(Mandatory)][string]$Service)
    $file = Get-SgaiLabComposeFile -LabId $LabId
    $project = Get-SgaiProjectName -LabId $LabId
    $id = (& docker compose -p $project -f $file ps -q $Service | Select-Object -First 1)
    if (-not $id) { throw "Konteyner bulunamadı: $Service" }
    return $id.Trim()
}

function Invoke-LabShell {
    # Konteyner içinde sh -c çalıştırır. Hata durumunda çıkış kodu ve çıktı döner; hata fırlatmaz.
    param([Parameter(Mandatory)][string]$ContainerId, [Parameter(Mandatory)][string]$Script)
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $out = & docker exec $ContainerId sh -c $Script 2>&1
        $code = $LASTEXITCODE
    }
    finally { $ErrorActionPreference = $previous }
    return [pscustomobject]@{ Code = $code; Output = ((@($out) | ForEach-Object { "$_" }) -join "`n") }
}

function Get-PromQuery {
    param([string]$Query)
    $encoded = [uri]::EscapeDataString($Query)
    $prom = Get-LabContainerId -Service 'prometheus'
    return Invoke-LabShell -ContainerId $prom -Script ('wget -qO- "http://127.0.0.1:9090/api/v1/query?query=' + $encoded + '"')
}

function Get-MailpitMessages {
    $prom = Get-LabContainerId -Service 'prometheus'
    return Invoke-LabShell -ContainerId $prom -Script 'wget -qO- "http://mailpit:8025/api/v1/messages"'
}

function Wait-Until {
    param([scriptblock]$Condition, [int]$Seconds, [string]$What)
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        if (& $Condition) { return $true }
        Start-Sleep -Seconds 3
    }
    return $false
}

function Initialize-LabSecretFiles {
    $dir = Initialize-SgaiLabSecrets -LabId $LabId -Names @('POSTGRES_PASSWORD')
    $pw = Get-SgaiLabSecret -LabId $LabId -Name 'POSTGRES_PASSWORD'
    # DSN dosyası: değer yazdırılmaz; yalnızca ${SGAI_LAB_SECRET_DIR} altında yazılır.
    Set-Content -Path (Join-Path $dir 'pg_exporter_dsn.env') -Value ('DATA_SOURCE_NAME=postgresql://postgres:' + $pw + '@postgres:5432/sgai_lab?sslmode=disable') -Encoding ascii
    Copy-Item -Path (Join-Path $PSScriptRoot 'alertmanager\alertmanager.yml.tmpl') -Destination (Join-Path $dir 'alertmanager.yml') -Force
    # postgres_password.env Initialize tarafından POSTGRES_PASSWORD=<değer> olarak yazıldı.
    return $dir
}

function Start-LabUp {
    Assert-SgaiNoLabResidue -LabId $LabId
    Assert-SgaiRam -MinMiB 1536
    $null = Initialize-LabSecretFiles

    $repo = Get-SgaiRepoRoot
    $promRules = Join-Path $PSScriptRoot 'prometheus\rules'
    $promCfg = Join-Path $PSScriptRoot 'prometheus'
    # Statik denetim: promtool ve amtool yalnızca bu laboratuvarın dosyalarını okur, ağ kapalı, yan etkisiz.
    & docker run --rm --network none --entrypoint promtool -v "${promCfg}:/cfg:ro" $ToolImage check config /cfg/prometheus.yml
    if ($LASTEXITCODE -ne 0) { throw 'promtool check config başarısız' }
    & docker run --rm --network none --entrypoint promtool -v "${promRules}:/rules:ro" $ToolImage check rules /rules/sgai-alerts.yml
    if ($LASTEXITCODE -ne 0) { throw 'promtool check rules başarısız' }
    $amDir = Get-SgaiSecretDir -LabId $LabId
    & docker run --rm --network none --entrypoint amtool -v "${amDir}:/am:ro" $AmImage check-config /am/alertmanager.yml
    if ($LASTEXITCODE -ne 0) { throw 'amtool check-config başarısız' }
    Write-Output 'promtool and amtool checks passed'

    Invoke-SgaiLabCompose -LabId $LabId -Args @('up', '-d')
    $prom = Get-LabContainerId -Service 'prometheus'
    $ready = Wait-Until -What 'prometheus hazır' -Seconds 120 -Condition {
        (Invoke-LabShell -ContainerId $prom -Script 'wget -qO- http://127.0.0.1:9090/-/ready').Code -eq 0
    }
    if (-not $ready) { throw 'prometheus 120 sn içinde hazır olmadı' }
    Write-Output 'up complete'
}

function Invoke-LabTests {
    $results = @()

    # A1 hedefler
    $t = Get-PromQuery -Query 'up'
    $targetsUp = ([regex]::Matches($t.Output, '"value":\[[^\]]*,"1"\]')).Count
    Write-SgaiLabResult -Scenario 'A1-targets-up' -Pass ($targetsUp -eq 3) -Detail "up=1 targets=$targetsUp"

    # A2 metrik adları
    $ex = Get-LabContainerId -Service 'prometheus'
    $metrics = Invoke-LabShell -ContainerId $ex -Script 'wget -qO- http://postgres-exporter:9187/metrics'
    $hasPgUp = $metrics.Output -match '(?m)^pg_up 1'
    $hasActivity = $metrics.Output -match '(?m)^pg_stat_activity_count'
    Write-SgaiLabResult -Scenario 'A2-metrics-exist' -Pass ($hasPgUp -and $hasActivity) -Detail "pg_up_1=$hasPgUp pg_stat_activity_count=$hasActivity"

    # A3 başlangıçta firing yok
    $alerts = Invoke-LabShell -ContainerId $ex -Script 'wget -qO- http://127.0.0.1:9090/api/v1/alerts'
    $firingNow = ([regex]::Matches($alerts.Output, '"state":"firing"')).Count
    Write-SgaiLabResult -Scenario 'A3-no-alerts-baseline' -Pass ($firingNow -eq 0) -Detail "firing=$firingNow"

    # A4 postgres durdur
    $tStop = Get-Date
    Invoke-SgaiLabCompose -LabId $LabId -Args @('stop', 'postgres')
    Write-Output ("T_STOP=" + $tStop.ToString('o'))
    Write-SgaiLabResult -Scenario 'A4-postgres-down' -Pass $true -Detail 'postgres stopped (compose stop succeeded)'

    # A5 SgaiPostgresDown firing
    $firing = Wait-Until -What 'SgaiPostgresDown firing' -Seconds 90 -Condition {
        ((Invoke-LabShell -ContainerId $ex -Script 'wget -qO- http://127.0.0.1:9090/api/v1/alerts').Output -match 'SgaiPostgresDown.*"state":"firing"|"state":"firing".*SgaiPostgresDown')
    }
    $tFiring = Get-Date
    Write-SgaiLabResult -Scenario 'A5-alert-firing' -Pass $firing -Detail ("detect_s=" + [int]($tFiring - $tStop).TotalSeconds)

    # A6 e-posta (sysadmins)
    $mail = Wait-Until -What 'sysadmins e-posta' -Seconds 60 -Condition {
        $m = (Get-MailpitMessages).Output
        ($m -match 'sysadmins@ad.serumayged.test') -and ($m -match 'SgaiPostgresDown') -and ($m -match 'FIRING')
    }
    $tEmail = Get-Date
    Write-SgaiLabResult -Scenario 'A6-email-firing' -Pass $mail -Detail ("notify_s=" + [int]($tEmail - $tStop).TotalSeconds)

    # A7 inhibit: bağlantı uyarısı bastırılmalı
    $m = (Get-MailpitMessages).Output
    $inhibited = -not ($m -match 'SgaiPostgresConnectionsHigh')
    Write-SgaiLabResult -Scenario 'A7-inhibit' -Pass $inhibited -Detail 'SgaiPostgresConnectionsHigh bildirimi yok'

    # A8 postgres başlat
    $tStart = Get-Date
    Invoke-SgaiLabCompose -LabId $LabId -Args @('start', 'postgres')
    Write-Output ("T_START=" + $tStart.ToString('o'))
    Write-SgaiLabResult -Scenario 'A8-postgres-up' -Pass $true -Detail 'postgres started (compose start succeeded)'

    # A9 çözülme
    $resolved = Wait-Until -What 'alarm çözüldü' -Seconds 90 -Condition {
        -not ((Invoke-LabShell -ContainerId $ex -Script 'wget -qO- http://127.0.0.1:9090/api/v1/alerts').Output -match 'SgaiPostgresDown.*"state":"firing"|"state":"firing".*SgaiPostgresDown')
    }
    $tResolved = Get-Date
    Write-SgaiLabResult -Scenario 'A9-alert-resolved' -Pass $resolved -Detail ("resolved_s=" + [int]($tResolved - $tStart).TotalSeconds)

    # A10 RESOLVED e-postası
    $resolvedMail = Wait-Until -What 'RESOLVED e-posta' -Seconds 60 -Condition {
        ((Get-MailpitMessages).Output -match 'RESOLVED')
    }
    $tEmailResolved = Get-Date
    Write-SgaiLabResult -Scenario 'A10-email-resolved' -Pass $resolvedMail -Detail ("resolved_notify_s=" + [int]($tEmailResolved - $tStart).TotalSeconds)

    # A11 exporter durdur -> SgaiTargetDown -> ops e-postası -> başlat
    Invoke-SgaiLabCompose -LabId $LabId -Args @('stop', 'postgres-exporter')
    $targetFiring = Wait-Until -What 'SgaiTargetDown' -Seconds 120 -Condition {
        ((Invoke-LabShell -ContainerId $ex -Script 'wget -qO- http://127.0.0.1:9090/api/v1/alerts').Output -match 'SgaiTargetDown')
    }
    $opsMail = Wait-Until -What 'ops e-posta' -Seconds 90 -Condition {
        ((Get-MailpitMessages).Output -match 'ops@ad.serumayged.test') -and ((Get-MailpitMessages).Output -match 'SgaiTargetDown')
    }
    Invoke-SgaiLabCompose -LabId $LabId -Args @('start', 'postgres-exporter')
    Write-SgaiLabResult -Scenario 'A11-exporter-down' -Pass ($targetFiring -and $opsMail) -Detail "firing=$targetFiring ops_mail=$opsMail"

    # A12 süreler
    Write-SgaiLabResult -Scenario 'A12-timing' -Pass $true -Detail 'süreler yukarıdaki satırlarda; for, scrape_interval ve group_wait değerlerine bağlıdır'
}

function Invoke-LabDownAll {
    Invoke-SgaiLabDown -LabId $LabId
}

switch ($Mode) {
    'up' {
        Start-LabUp
        exit 0
    }
    'test' {
        Invoke-LabTests
        exit (Complete-SgaiLabTest)
    }
    'down' {
        Invoke-LabDownAll
        Write-Output 'down complete'
        exit 0
    }
    'all' {
        $code = 1
        try {
            Start-LabUp
            Invoke-LabTests
            $code = Complete-SgaiLabTest
        }
        finally {
            Invoke-LabDownAll
        }
        exit $code
    }
}
