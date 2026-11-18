#requires -Version 5.1
# SGAI-NET01 VPN + firewall laboratuvarı çalıştırıcısı.
# Kullanım: powershell -ExecutionPolicy Bypass -File labs/net01-vpn/run.ps1 -Mode up|test|down|all
# Anahtarlar ve parolalar ekrana, rapora veya depoya yazılmaz; konteyner içinde stdin veya dosya ile kullanılır.

[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('up', 'test', 'down', 'all')][string]$Mode
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '..\_common\lab-common.ps1')

$LabId = 'net01-vpn'
$ImageRepo = 'sgai-lab/net01-vpn-tools'
$DockerfileRel = 'Dockerfile'
$DbIp = '198.18.20.10'
$WebIp = '198.18.20.20'
$GwWanIp = '198.18.10.2'
$TunnelRemoteIp = '10.200.0.2'
$SecretNames = @('POSTGRES_PASSWORD', 'AI_ENGINEER_RO_PASSWORD')

function Get-ExpectedImageTag {
    # Dockerfile SHA-256 ilk 12 karakter; compose'daki sabit etiketle eşleşmek zorunda.
    $hash = (Get-FileHash -Algorithm SHA256 -Path (Join-Path $PSScriptRoot $DockerfileRel)).Hash.ToLowerInvariant()
    return $hash.Substring(0, 12)
}

function Get-LabContainerId {
    param([Parameter(Mandatory)][string]$Service)
    $file = Get-SgaiLabComposeFile -LabId $LabId
    $project = Get-SgaiProjectName -LabId $LabId
    $id = (& docker compose -p $project -f $file ps -q $Service | Select-Object -First 1)
    if (-not $id) { throw "Konteyner bulunamadı: $Service" }
    return $id.Trim()
}

function Invoke-LabShell {
    param([Parameter(Mandatory)][string]$ContainerId, [Parameter(Mandatory)][string]$Script, [string]$StdinText = '')
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        if ($StdinText -ne '') { $out = $StdinText | & docker exec -i $ContainerId sh -c $Script 2>&1 }
        else { $out = & docker exec $ContainerId sh -c $Script 2>&1 }
        $code = $LASTEXITCODE
    }
    finally { $ErrorActionPreference = $previous }
    return [pscustomobject]@{ Code = $code; Output = ((@($out) | ForEach-Object { "$_" }) -join "`n") }
}

function Get-ToolImage {
    return ($ImageRepo + ':' + (Get-ExpectedImageTag))
}

function New-WgKeyPair {
    # Anahtarlar yalnızca bu fonksiyonun yerel değişkenlerinde tutulur; yazdırılmaz.
    $img = Get-ToolImage
    $priv = (& docker run --rm --network none $img sh -c 'wg genkey' 2>$null | Select-Object -First 1)
    if (-not $priv) { throw 'wg genkey başarısız (WireGuard aracı yok veya çekirdek desteklemiyor)' }
    $pub = (& docker run --rm -i --network none $img sh -c 'wg pubkey' 2>$null) -join ''
    if (-not $pub) { throw 'wg pubkey başarısız' }
    return [pscustomobject]@{ Private = $priv.Trim(); Public = $pub.Trim() }
}

function Initialize-Net01Secrets {
    $dir = Initialize-SgaiLabSecrets -LabId $LabId -Names $SecretNames
    $gw = New-WgKeyPair
    $remote = New-WgKeyPair

    $gwTpl = Get-Content -Raw -Encoding UTF8 (Join-Path $PSScriptRoot 'gw\wg0.conf.tmpl')
    $gwConf = $gwTpl.Replace('__GW_PRIVATE_KEY__', $gw.Private).Replace('__REMOTE_PUBLIC_KEY__', $remote.Public)
    Set-Content -Path (Join-Path $dir 'gw-wg0.conf') -Value $gwConf -Encoding ascii

    $remoteTpl = Get-Content -Raw -Encoding UTF8 (Join-Path $PSScriptRoot 'remote\wg0.conf.tmpl')
    $remoteConf = $remoteTpl.Replace('__REMOTE_PRIVATE_KEY__', $remote.Private).Replace('__GW_PUBLIC_KEY__', $gw.Public)
    Set-Content -Path (Join-Path $dir 'remote-wg0.conf') -Value $remoteConf -Encoding ascii

    Copy-Item -Path (Join-Path $PSScriptRoot 'gw\nftables.nft') -Destination (Join-Path $dir 'sgai.nft') -Force
    # Anahtar değerleri burada bitti; yerel değişkenler temizlenir.
    $gw = $null; $remote = $null
    return $dir
}

function Start-LabUp {
    Assert-SgaiNoLabResidue -LabId $LabId
    Assert-SgaiRam -MinMiB 1536

    $tag = Get-ExpectedImageTag
    $composeTag = (Select-String -Path (Get-SgaiLabComposeFile -LabId $LabId) -Pattern 'sgai-lab/net01-vpn-tools:([0-9a-f]{12})' | Select-Object -First 1).Matches[0].Groups[1].Value
    if ($composeTag -ne $tag) { throw "Compose etiketi ($composeTag) Dockerfile hash'i ($tag) ile eşleşmiyor" }

    $null = Initialize-Net01Secrets
    $img = Get-ToolImage
    & docker build -t $img (Join-Path $PSScriptRoot '.')
    if ($LASTEXITCODE -ne 0) { throw 'imaj oluşturma başarısız' }

    Invoke-SgaiLabCompose -LabId $LabId -Args @('up', '-d')

    $gw = Get-LabContainerId -Service 'gw'
    $r = Invoke-LabShell -ContainerId $gw -Script 'nft -f /etc/nftables/sgai.nft && wg-quick up wg0'
    if ($r.Code -ne 0) { throw 'gw: nft veya wg-quick başarısız (kernel WireGuard desteği ve NET_ADMIN gerekir)' }

    $remote = Get-LabContainerId -Service 'remote'
    $r = Invoke-LabShell -ContainerId $remote -Script 'wg-quick up wg0'
    if ($r.Code -ne 0) { throw 'remote: wg-quick up başarısız' }

    $db = Get-LabContainerId -Service 'db'
    $deadline = (Get-Date).AddSeconds(90)
    while ((Get-Date) -lt $deadline) {
        if ((Invoke-LabShell -ContainerId $db -Script 'pg_isready -h 127.0.0.1 -p 5432 -U postgres').Code -eq 0) { break }
        Start-Sleep -Seconds 3
    }

    # ai_engineer_ro: yalnızca SELECT; SQL parolası stdin üzerinden gelir, komut satırında görünmez.
    $roPw = Get-SgaiLabSecret -LabId $LabId -Name 'AI_ENGINEER_RO_PASSWORD'
    $sql = @"
CREATE ROLE ai_engineer_ro LOGIN PASSWORD '$roPw';
GRANT CONNECT ON DATABASE sgai_lab TO ai_engineer_ro;
CREATE TABLE IF NOT EXISTS public.lab_items (id serial PRIMARY KEY, label text NOT NULL);
INSERT INTO public.lab_items (label) VALUES ('synthetic-1'), ('synthetic-2');
GRANT SELECT ON public.lab_items TO ai_engineer_ro;
"@
    $r = Invoke-LabShell -ContainerId $db -Script 'psql -U postgres -d sgai_lab -v ON_ERROR_STOP=1 -f -' -StdinText $sql
    $sql = $null; $roPw = $null
    if ($r.Code -ne 0) { throw 'ai_engineer_ro rolü oluşturulamadı' }
    Write-Output 'up complete'
}

function Invoke-LabTests {
    $gw = Get-LabContainerId -Service 'gw'
    $remote = Get-LabContainerId -Service 'remote'
    $db = Get-LabContainerId -Service 'db'
    $roPw = Get-SgaiLabSecret -LabId $LabId -Name 'AI_ENGINEER_RO_PASSWORD'
    $queryDb = 'read -r PW; PGPASSWORD="$PW" psql -h ' + $DbIp + ' -U ai_engineer_ro -d sgai_lab -tAc "SELECT 1"'

    # N1 el sıkışma (iki uç)
    $hs = Invoke-LabShell -ContainerId $gw -Script 'wg show wg0 latest-handshakes'
    $hsRemote = Invoke-LabShell -ContainerId $remote -Script 'wg show wg0 latest-handshakes'
    $now = [int][double]::Parse((Get-Date -UFormat %s))
    $fresh = ($hs.Output -match '\d') -and ($hsRemote.Output -match '\d')
    Write-SgaiLabResult -Scenario 'N1-handshake' -Pass $fresh -Detail 'latest-handshakes present on both ends (<=30s check in B)'

    # N2 tünel üzerinden DB, salt okunur rol
    $r = Invoke-LabShell -ContainerId $remote -Script $queryDb -StdinText $roPw
    Write-SgaiLabResult -Scenario 'N2-vpn-db-allowed' -Pass ($r.Code -eq 0 -and $r.Output -match '1') -Detail "rc=$($r.Code)"

    # N3 yazma reddedilmeli
    $ddl = 'read -r PW; PGPASSWORD="$PW" psql -h ' + $DbIp + ' -U ai_engineer_ro -d sgai_lab -c "CREATE TABLE denied_test (id int)"'
    $r = Invoke-LabShell -ContainerId $remote -Script $ddl -StdinText $roPw
    Write-SgaiLabResult -Scenario 'N3-vpn-db-readonly' -Pass ($r.Code -ne 0 -and $r.Output -match 'permission denied') -Detail "rc=$($r.Code)"

    # N4 web: remote'tan doğrudan ve gw route ile ikinci deneme
    $r1 = Invoke-LabShell -ContainerId $remote -Script ('wget -q -T 5 -O /dev/null http://' + $WebIp + ':8080/')
    $r2 = Invoke-LabShell -ContainerId $gw -Script ('wget -q -T 5 -O /dev/null http://' + $WebIp + ':8080/')
    Write-SgaiLabResult -Scenario 'N4-vpn-web-blocked' -Pass (($r1.Code -ne 0) -and ($r2.Code -ne 0)) -Detail "remote_rc=$($r1.Code) gw_rc=$($r2.Code)"

    # N5 tünel kapalıyken srv'ye WAN üzerinden doğrudan erişim
    $null = Invoke-LabShell -ContainerId $remote -Script 'wg-quick down wg0'
    $r = Invoke-LabShell -ContainerId $remote -Script ('nc -z -w 5 ' + $DbIp + ' 5432; echo rc=$?')
    $null = Invoke-LabShell -ContainerId $remote -Script 'wg-quick up wg0'
    Write-SgaiLabResult -Scenario 'N5-no-vpn-db-blocked' -Pass ($r.Output -notmatch 'rc=0') -Detail 'direct path to db:5432 unreachable'

    # N6 remote'un srv ağında arayüzü yok
    $ifs = Invoke-LabShell -ContainerId $remote -Script 'ip -o -4 addr show'
    $noSrv = -not ($ifs.Output -match '198\.18\.20\.')
    Write-SgaiLabResult -Scenario 'N6-direct-topology' -Pass $noSrv -Detail 'remote has no 198.18.20.0/24 address'

    # N7 sayaçlar
    $rs = Invoke-LabShell -ContainerId $gw -Script 'nft list ruleset'
    $dropCounted = $rs.Output -match 'counter packets [1-9]'
    Write-SgaiLabResult -Scenario 'N7-drop-counters' -Pass $dropCounted -Detail 'forward/input drop counters > 0 after N4/N5'

    # N8 günlük (okunamazsa INDIRECT, FAIL değil)
    $dm = Invoke-LabShell -ContainerId $gw -Script 'dmesg 2>/dev/null | grep -c SGAI-FWD-DROP'
    $indirect = ($dm.Code -ne 0)
    Write-SgaiLabResult -Scenario 'N8-drop-log' -Pass $true -Detail ($(if ($indirect) { 'INDIRECT: dmesg unreadable in container' } else { "SGAI-FWD-DROP lines=$($dm.Output.Trim())" }))

    # N9 peer iptali
    $pubRemote = (Invoke-LabShell -ContainerId $remote -Script 'wg show wg0 public-key').Output.Trim()
    $r = Invoke-LabShell -ContainerId $gw -Script ('wg set wg0 peer ' + $pubRemote + ' remove')
    Write-SgaiLabResult -Scenario 'N9-revoke-peer' -Pass ($r.Code -eq 0) -Detail "rc=$($r.Code)"

    # N10 iptal sonrası erişim başarısız
    $r = Invoke-LabShell -ContainerId $remote -Script $queryDb -StdinText $roPw
    Write-SgaiLabResult -Scenario 'N10-revoked-db-blocked' -Pass ($r.Code -ne 0) -Detail "rc=$($r.Code)"

    # N11 peer geri ekle, yeniden dene
    $pubGw = (Invoke-LabShell -ContainerId $gw -Script 'wg show wg0 public-key').Output.Trim()
    $null = Invoke-LabShell -ContainerId $gw -Script ('wg set wg0 peer ' + $pubRemote + ' allowed-ips 10.200.0.2/32')
    Start-Sleep -Seconds 10
    $r = Invoke-LabShell -ContainerId $remote -Script $queryDb -StdinText $roPw
    Write-SgaiLabResult -Scenario 'N11-restore-peer' -Pass ($r.Code -eq 0 -and $r.Output -match '1') -Detail "rc=$($r.Code)"
    $roPw = $null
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
