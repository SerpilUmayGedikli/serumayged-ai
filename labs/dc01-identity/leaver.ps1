#requires -Version 5.1
# Laboratuvar içi "işten ayrılma" süreci (SGAI-DC01 kimlik laboratuvarı).
# Adımlar: 1) tüm groupOfNames gruplarından çıkar, 2) parolayı rastgele (kaydedilmeyen) değere çevir,
# 3) girdiyi ou=DisabledAccounts altına taşı. Her adım AUDIT satırı yazar; bir adım başarısızsa dur ve çıkış kodu 1.
# Parolalar ekrana yazılmaz ve hiçbir dosyaya kaydedilmez. Yönetici parolası konteyner ortamından okunur.

[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$User
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '..\_common\lab-common.ps1')

$LabId = 'dc01-identity'
$BaseDn = 'dc=ad,dc=serumayged,dc=test'
$AdminDn = "cn=admin,$BaseDn"

if ($User -notmatch '^[a-z][a-z0-9.\-]*$') { Write-Output "AUDIT $(Get-Date -Format o) leaver $User input FAIL"; exit 1 }
$UserDn = "uid=$User,ou=Users,$BaseDn"
$DisabledRdn = "uid=$User"
$DisabledSuperior = "ou=DisabledAccounts,$BaseDn"

function Write-Audit {
    param([string]$Step, [bool]$Ok)
    $state = if ($Ok) { 'OK' } else { 'FAIL' }
    Write-Output ("AUDIT {0} leaver {1} {2} {3}" -f (Get-Date -Format o), $User, $Step, $state)
}

function Get-LdapContainerId {
    $file = Get-SgaiLabComposeFile -LabId $LabId
    $project = Get-SgaiProjectName -LabId $LabId
    $id = (& docker compose -p $project -f $file ps -q openldap | Select-Object -First 1)
    if (-not $id) { throw 'openldap konteyneri bulunamadı' }
    return $id.Trim()
}

function Invoke-LdapInContainer {
    param([string]$ContainerId, [string]$Script, [string]$StdinText = '')
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        if ($StdinText -ne '') { $out = $StdinText | & docker exec -i $ContainerId sh -c (ConvertTo-SgaiNativeArgument $Script) 2>&1 }
        else { $out = & docker exec $ContainerId sh -c (ConvertTo-SgaiNativeArgument $Script) 2>&1 }
        $code = $LASTEXITCODE
    }
    finally { $ErrorActionPreference = $previous }
    return [pscustomobject]@{ Code = $code; Output = ((@($out) | ForEach-Object { "$_" }) -join "`n") }
}

function Get-DnValues {
    param([string]$Text)
    return @([regex]::Matches($Text, '(?m)^dn:\s*(.+)$') | ForEach-Object { $_.Groups[1].Value.Trim() })
}

$ldap = Get-LdapContainerId
$adminAuth = '-x -H ldap://localhost -D "' + $AdminDn + '" -w "$LDAP_ADMIN_PASSWORD"'

# Ön kontrol: kullanıcı mevcut mu?
$exists = Invoke-LdapInContainer -ContainerId $ldap -Script ('ldapsearch -LLL ' + $adminAuth + ' -b "ou=Users,' + $BaseDn + '" "(uid=' + $User + ')" dn')
$existsCount = (Get-DnValues $exists.Output).Count
if ($exists.Code -ne 0 -or $existsCount -ne 1) {
    Write-Audit -Step 'precheck' -Ok $false
    exit 1
}
Write-Audit -Step 'precheck' -Ok $true

# Adım 1: tüm gruplardan çıkar
$groupsOut = Invoke-LdapInContainer -ContainerId $ldap -Script ('ldapsearch -LLL ' + $adminAuth + ' -b "ou=Groups,' + $BaseDn + '" "(member=' + $UserDn + ')" dn')
$groupDns = Get-DnValues $groupsOut.Output
$groupsOk = ($groupsOut.Code -eq 0)
foreach ($group in $groupDns) {
    $ldif = "dn: $group`nchangetype: modify`ndelete: member`nmember: $UserDn`n"
    $mod = Invoke-LdapInContainer -ContainerId $ldap -Script ('tr -d ''\015'' | ldapmodify ' + $adminAuth + ' -f /dev/stdin') -StdinText $ldif
    if ($mod.Code -ne 0) { $groupsOk = $false; break }
}
Write-Audit -Step 'remove-groups' -Ok $groupsOk
if (-not $groupsOk) { exit 1 }

# Adım 2: parolayı rastgele, kaydedilmeyen bir değere çevir
$newPw = [guid]::NewGuid().ToString('N')
$pwOut = Invoke-LdapInContainer -ContainerId $ldap -Script ('read -r PW; PW=$(printf %s "$PW" | tr -d ''\015''); ldappasswd -x -H ldap://localhost -D "' + $AdminDn + '" -w "$LDAP_ADMIN_PASSWORD" -s "$PW" "' + $UserDn + '"') -StdinText $newPw
$newPw = $null
Write-Audit -Step 'rotate-password' -Ok ($pwOut.Code -eq 0)
if ($pwOut.Code -ne 0) { exit 1 }

# Adım 3: ou=DisabledAccounts altına taşı
$moveOut = Invoke-LdapInContainer -ContainerId $ldap -Script ('ldapmodrdn ' + $adminAuth + ' -r -s "' + $DisabledSuperior + '" "' + $UserDn + '" "' + $DisabledRdn + '"')
Write-Audit -Step 'move-disabled' -Ok ($moveOut.Code -eq 0)
if ($moveOut.Code -ne 0) { exit 1 }

exit 0
