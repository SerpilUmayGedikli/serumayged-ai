#requires -Version 5.1
# SGAI-DC01 kimlik laboratuvarı çalıştırıcısı.
# Kullanım: powershell -ExecutionPolicy Bypass -File labs/dc01-identity/run.ps1 -Mode up|test|down|all
# Parolalar komut satırına veya çıktıya yazılmaz; konteynerler içinde ortam değişkeni ya da stdin ile kullanılır.

[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('up', 'test', 'down', 'all')][string]$Mode
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '..\_common\lab-common.ps1')

$LabId = 'dc01-identity'
$BaseDn = 'dc=ad,dc=serumayged,dc=test'
$AdminDn = "cn=admin,$BaseDn"
$SvcDn = "uid=svc-radius,ou=ServiceAccounts,$BaseDn"
$UserDn = @{
    'admin'       = "uid=admin,ou=Users,$BaseDn"
    'ai.engineer' = "uid=ai.engineer,ou=Users,$BaseDn"
    'devops'      = "uid=devops,ou=Users,$BaseDn"
    'developer'   = "uid=developer,ou=Users,$BaseDn"
    'intern'      = "uid=intern,ou=Users,$BaseDn"
}
$UserSecret = @{
    'admin'       = 'SGAI_PW_ADMIN'
    'ai.engineer' = 'SGAI_PW_AI_ENGINEER'
    'devops'      = 'SGAI_PW_DEVOPS'
    'developer'   = 'SGAI_PW_DEVELOPER'
    'intern'      = 'SGAI_PW_INTERN'
}
$SecretNames = @('LDAP_ADMIN_PASSWORD', 'SGAI_LDAP_BIND_PW', 'SGAI_RADIUS_CLIENT_SECRET') + @($UserSecret.Values)

function Get-LabContainerId {
    param([Parameter(Mandatory)][string]$Service)
    $file = Get-SgaiLabComposeFile -LabId $LabId
    $project = Get-SgaiProjectName -LabId $LabId
    $id = (& docker compose -p $project -f $file ps -q $Service | Select-Object -First 1)
    if (-not $id) { throw "Konteyner bulunamadı: $Service" }
    return $id.Trim()
}

function Invoke-LabContainer {
    # Script sh -c ile çalışır. StdinText varsa boru ile verilir (parola gibi değerler için).
    param(
        [Parameter(Mandatory)][string]$ContainerId,
        [Parameter(Mandatory)][string]$Script,
        [string]$StdinText = ''
    )
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        if ($StdinText -ne '') {
            $out = $StdinText | & docker exec -i $ContainerId sh -c (ConvertTo-SgaiNativeArgument $Script) 2>&1
        }
        else {
            $out = & docker exec $ContainerId sh -c (ConvertTo-SgaiNativeArgument $Script) 2>&1
        }
        $code = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $previous
    }
    $text = (@($out) | ForEach-Object { "$_" }) -join "`n"
    return [pscustomobject]@{ Code = $code; Output = $text }
}

function Get-DnValues {
    param([string]$Text)
    return @([regex]::Matches($Text, '(?m)^dn:\s*(.+)$') | ForEach-Object { $_.Groups[1].Value.Trim() })
}

function Expand-Template {
    param([string]$Template)
    return $Template.Replace('{BASE}', $BaseDn).Replace('{ADMIN}', $AdminDn).Replace('{SVC}', $SvcDn)
}

function Test-LdapBind {
    param([string]$ContainerId, [string]$Dn, [string]$Password)
    $script = Expand-Template 'read -r PW; PW=$(printf %s "$PW" | tr -d ''\015''); ldapwhoami -x -H ldap://localhost -D "{DN}" -w "$PW"'
    $script = $script.Replace('{DN}', $Dn)
    return Invoke-LabContainer -ContainerId $ContainerId -Script $script -StdinText $Password
}

function Invoke-RadiusAuth {
    param([string]$ContainerId, [string]$User, [string]$Password)
    $script = 'read -r PW; PW=$(printf %s "$PW" | tr -d ''\015''); radtest "{USER}" "$PW" 127.0.0.1 0 "$SGAI_RADIUS_CLIENT_SECRET"'.Replace('{USER}', $User)
    return Invoke-LabContainer -ContainerId $ContainerId -Script $script -StdinText $Password
}

function Wait-Until {
    param([scriptblock]$Condition, [int]$Seconds, [string]$What)
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        if (& $Condition) { return }
        Start-Sleep -Seconds 5
    }
    throw "Zaman aşımı: $What ($Seconds sn)"
}

function Start-LabUp {
    Assert-SgaiNoLabResidue -LabId $LabId
    Assert-SgaiRam -MinMiB 1536
    $null = Initialize-SgaiLabSecrets -LabId $LabId -Names $SecretNames
    Write-Output "secrets prepared (values and paths not shown)"
    Invoke-SgaiLabCompose -LabId $LabId -Args @('up', '-d')

    $ldap = Get-LabContainerId -Service 'openldap'
    $probe = 'ldapwhoami -x -H ldap://localhost -D "{ADMIN}" -w "$LDAP_ADMIN_PASSWORD"'.Replace('{ADMIN}', $AdminDn)
    Wait-Until -What 'OpenLDAP hazır' -Seconds 90 -Condition {
        (Invoke-LabContainer -ContainerId $ldap -Script $probe).Code -eq 0
    }

    $seedScript = 'tr -d ''\015'' | ldapadd -x -c -H ldap://localhost -D "{ADMIN}" -w "$LDAP_ADMIN_PASSWORD" -f /dev/stdin'.Replace('{ADMIN}', $AdminDn)
    $seed = Get-Content -Raw -Encoding UTF8 (Join-Path $PSScriptRoot 'ldap\seed.ldif')
    $r1 = Invoke-LabContainer -ContainerId $ldap -Script $seedScript -StdinText $seed
    if ($r1.Code -ne 0) {
        # ldapadd çıktısı yalnızca DN ve hata metni içerir; parola içermez.
        ($r1.Output -split "`n" | Select-Object -First 20) | ForEach-Object { Write-Output "ldapadd: $_" }
        throw "seed.ldif yüklenemedi (rc=$($r1.Code))"
    }
    $disabled = Get-Content -Raw -Encoding UTF8 (Join-Path $PSScriptRoot 'ldap\disabled-ou.ldif')
    $r2 = Invoke-LabContainer -ContainerId $ldap -Script $seedScript -StdinText $disabled
    if ($r2.Code -ne 0) {
        ($r2.Output -split "`n" | Select-Object -First 20) | ForEach-Object { Write-Output "ldapadd: $_" }
        throw "disabled-ou.ldif yüklenemedi (rc=$($r2.Code))"
    }
    Write-Output "seed loaded"

    $setPw = 'read -r PW; PW=$(printf %s "$PW" | tr -d ''\015''); ldappasswd -x -H ldap://localhost -D "{ADMIN}" -w "$LDAP_ADMIN_PASSWORD" -s "$PW" "{DN}"'
    $targets = @(@{ Dn = $SvcDn; Secret = 'SGAI_LDAP_BIND_PW' })
    foreach ($user in $UserDn.Keys) { $targets += @{ Dn = $UserDn[$user]; Secret = $UserSecret[$user] } }
    foreach ($t in $targets) {
        $script = $setPw.Replace('{ADMIN}', $AdminDn).Replace('{DN}', $t.Dn)
        $pw = Get-SgaiLabSecret -LabId $LabId -Name $t.Secret
        $r = Invoke-LabContainer -ContainerId $ldap -Script $script -StdinText $pw
        if ($r.Code -ne 0) { throw "parola atanamadı: $($t.Dn) (rc=$($r.Code))" }
    }
    Write-Output "passwords assigned (values not shown)"

    $radius = Get-LabContainerId -Service 'freeradius'
    Wait-Until -What 'FreeRADIUS hazır' -Seconds 90 -Condition {
        (& docker logs $radius 2>&1 | Out-String) -match 'Ready to process requests'
    }
    Write-Output "up complete"
}

function Invoke-LabTests {
    $ldap = Get-LabContainerId -Service 'openldap'
    $radius = Get-LabContainerId -Service 'freeradius'

    # S1 envanter
    $users = Invoke-LabContainer -ContainerId $ldap -Script (Expand-Template 'ldapsearch -x -LLL -H ldap://localhost -D "{ADMIN}" -w "$LDAP_ADMIN_PASSWORD" -b "ou=Users,{BASE}" "(objectClass=inetOrgPerson)" dn')
    $groups = Invoke-LabContainer -ContainerId $ldap -Script (Expand-Template 'ldapsearch -x -LLL -H ldap://localhost -D "{ADMIN}" -w "$LDAP_ADMIN_PASSWORD" -b "ou=Groups,{BASE}" "(objectClass=groupOfNames)" dn')
    $nUsers = (Get-DnValues $users.Output).Count
    $nGroups = (Get-DnValues $groups.Output).Count
    Write-SgaiLabResult -Scenario 'S1-ldap-inventory' -Pass ($nUsers -eq 5 -and $nGroups -eq 6) -Detail "users=$nUsers groups=$nGroups"

    # S2 / S3 bind
    $aiPw = Get-SgaiLabSecret -LabId $LabId -Name $UserSecret['ai.engineer']
    $r = Test-LdapBind -ContainerId $ldap -Dn $UserDn['ai.engineer'] -Password $aiPw
    Write-SgaiLabResult -Scenario 'S2-ldap-bind-ok' -Pass ($r.Code -eq 0) -Detail "rc=$($r.Code)"
    $r = Test-LdapBind -ContainerId $ldap -Dn $UserDn['ai.engineer'] -Password ('wrong-' + [guid]::NewGuid().ToString('N'))
    Write-SgaiLabResult -Scenario 'S3-ldap-bind-wrong' -Pass ($r.Code -eq 49) -Detail "rc=$($r.Code)"

    # S4 StartTLS
    $r = Invoke-LabContainer -ContainerId $ldap -Script (Expand-Template 'LDAPTLS_REQCERT=allow ldapsearch -x -ZZ -H ldap://localhost -b "{BASE}" -s base -LLL dn')
    Write-SgaiLabResult -Scenario 'S4-ldap-starttls' -Pass ($r.Code -eq 0) -Detail "rc=$($r.Code)"

    # S5 svc-radius salt okunur: başka bir kullanıcıyı değiştirme denemesi reddedilmeli
    $svcPw = Get-SgaiLabSecret -LabId $LabId -Name 'SGAI_LDAP_BIND_PW'
    $writeScript = Expand-Template 'read -r PW; PW=$(printf %s "$PW" | tr -d ''\015''); printf "dn: {DN}\nchangetype: modify\nreplace: description\ndescription: svc-write-test\n" | ldapmodify -x -H ldap://localhost -D "{SVC}" -w "$PW"'
    $writeScript = $writeScript.Replace('{DN}', $UserDn['intern'])
    $r = Invoke-LabContainer -ContainerId $ldap -Script $writeScript -StdinText $svcPw
    Write-SgaiLabResult -Scenario 'S5-svc-readonly' -Pass ($r.Code -ne 0) -Detail "rc=$($r.Code) (yazma reddedilmeli)"

    # S6 / S7 / S8 RADIUS
    $r = Invoke-RadiusAuth -ContainerId $radius -User 'ai.engineer' -Password $aiPw
    Write-SgaiLabResult -Scenario 'S6-radius-accept' -Pass ($r.Output -match 'Access-Accept') -Detail ($(if ($r.Output -match 'Access-Accept') { 'Access-Accept' } else { 'Access-Accept değil' }))
    $internPw = Get-SgaiLabSecret -LabId $LabId -Name $UserSecret['intern']
    $r = Invoke-RadiusAuth -ContainerId $radius -User 'intern' -Password $internPw
    Write-SgaiLabResult -Scenario 'S7-radius-reject-group' -Pass ($r.Output -match 'Access-Reject') -Detail ($(if ($r.Output -match 'Access-Reject') { 'Access-Reject' } else { 'Access-Reject değil' }))
    $devPw = Get-SgaiLabSecret -LabId $LabId -Name $UserSecret['devops']
    $r = Invoke-RadiusAuth -ContainerId $radius -User 'devops' -Password ('wrong-' + [guid]::NewGuid().ToString('N'))
    Write-SgaiLabResult -Scenario 'S8-radius-reject-password' -Pass ($r.Output -match 'Access-Reject') -Detail ($(if ($r.Output -match 'Access-Reject') { 'Access-Reject' } else { 'Access-Reject değil' }))

    # S9 leaver
    $leaver = Join-Path $PSScriptRoot 'leaver.ps1'
    & $leaver -User 'ai.engineer'
    $leaverCode = $LASTEXITCODE
    Write-SgaiLabResult -Scenario 'S9-leaver' -Pass ($leaverCode -eq 0) -Detail "rc=$leaverCode"

    # S10 LDAP tarafında kapatma
    $r = Test-LdapBind -ContainerId $ldap -Dn $UserDn['ai.engineer'] -Password $aiPw
    $bindFails = ($r.Code -ne 0)
    $inUsers = (Get-DnValues (Invoke-LabContainer -ContainerId $ldap -Script (Expand-Template 'ldapsearch -x -LLL -H ldap://localhost -D "{ADMIN}" -w "$LDAP_ADMIN_PASSWORD" -b "ou=Users,{BASE}" "(uid=ai.engineer)" dn')).Output).Count
    $inDisabled = (Get-DnValues (Invoke-LabContainer -ContainerId $ldap -Script (Expand-Template 'ldapsearch -x -LLL -H ldap://localhost -D "{ADMIN}" -w "$LDAP_ADMIN_PASSWORD" -b "ou=DisabledAccounts,{BASE}" "(uid=ai.engineer)" dn')).Output).Count
    $memberOf = (Get-DnValues (Invoke-LabContainer -ContainerId $ldap -Script (Expand-Template 'ldapsearch -x -LLL -H ldap://localhost -D "{ADMIN}" -w "$LDAP_ADMIN_PASSWORD" -b "ou=Groups,{BASE}" "(member=uid=ai.engineer,ou=Users,{BASE})" dn')).Output).Count
    $ok10 = $bindFails -and ($inUsers -eq 0) -and ($inDisabled -eq 1) -and ($memberOf -eq 0)
    Write-SgaiLabResult -Scenario 'S10-leaver-ldap' -Pass $ok10 -Detail "bindFails=$bindFails users=$inUsers disabled=$inDisabled groups=$memberOf"

    # S11 RADIUS tarafında kapatma (eski parola ile)
    $r = Invoke-RadiusAuth -ContainerId $radius -User 'ai.engineer' -Password $aiPw
    Write-SgaiLabResult -Scenario 'S11-leaver-radius' -Pass ($r.Output -match 'Access-Reject') -Detail ($(if ($r.Output -match 'Access-Reject') { 'Access-Reject' } else { 'Access-Reject değil' }))

    # S12 diğerleri etkilenmedi
    $r = Invoke-RadiusAuth -ContainerId $radius -User 'devops' -Password $devPw
    Write-SgaiLabResult -Scenario 'S12-others-unaffected' -Pass ($r.Output -match 'Access-Accept') -Detail ($(if ($r.Output -match 'Access-Accept') { 'Access-Accept' } else { 'Access-Accept değil' }))

    # S13 kimlik doğrulama logu (yalnızca sayılar yazılır; log içeriği ekrana basılmaz)
    $logs = (& docker logs $radius 2>&1 | Out-String)
    $okLines = ([regex]::Matches($logs, 'Login OK')).Count
    $rejLines = ([regex]::Matches($logs, 'Login incorrect')).Count
    Write-SgaiLabResult -Scenario 'S13-auth-log' -Pass ($okLines -ge 1 -and $rejLines -ge 3) -Detail "LoginOK=$okLines LoginIncorrect=$rejLines"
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
        Invoke-SgaiLabDown -LabId $LabId
        Write-Output "down complete"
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
            Invoke-SgaiLabDown -LabId $LabId
        }
        exit $code
    }
}
