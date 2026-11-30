"""Regression test for labs/_common/lab-common.ps1 path resolution (found during the Phase 21.30 part B run).

Get-SgaiRepoRoot used $MyInvocation.MyCommand.Path inside a function. Under Set-StrictMode that property does not
exist (MyCommand is a FunctionInfo), so every compose call of every lab (up, test, down) failed.

1. Static: no $MyInvocation.MyCommand.Path in lab-common.ps1; the directory comes from $PSScriptRoot at script scope.
2. Runtime (only where Windows PowerShell is available): dot-source the helper with StrictMode, as run.ps1 does, and
   resolve the compose file of every lab. No Docker command is run; nothing is written.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COMMON = ROOT / "labs" / "_common" / "lab-common.ps1"
text = COMMON.read_text(encoding="utf-8")

assert "$MyInvocation.MyCommand.Path" not in text, "lab-common.ps1 must not use $MyInvocation.MyCommand.Path (fails inside functions under StrictMode)"
assert "$script:SgaiCommonDir = $PSScriptRoot" in text, "the helper directory must be captured at script scope"
body = text.split("function Get-SgaiRepoRoot", 1)[1].split("}", 1)[0]
assert "$script:SgaiCommonDir" in body, "Get-SgaiRepoRoot must use the captured directory"

# Second finding of the same run: when a lab stopped before `up` (for example at the RAM gate), the `finally` cleanup
# ran `compose down`, which failed on the not-yet-generated env_file paths and hid the real error.
down = text.split("function Invoke-SgaiLabDown", 1)[1]
assert down.index("Get-SgaiLabResidue") < down.index("'down', '-v', '--remove-orphans'"), \
    "Invoke-SgaiLabDown must skip compose down when the lab project has no resources"
assert "function Get-SgaiLabResidue" in text and "@(Get-SgaiLabResidue -LabId $LabId)" in text.split("function Assert-SgaiNoLabResidue", 1)[1].split("function ", 1)[0], \
    "Assert-SgaiNoLabResidue and Invoke-SgaiLabDown must share one residue query"

# Third finding (seed.ldif rc=247): Windows PowerShell 5.1 wrote the UTF-8 console BOM in front of every piped
# text and appended CRLF, so LDIF line 1 became invalid. The helper sets BOM-free UTF-8 for the lab process, and
# every dc01-identity container command that reads stdin removes \r.
assert "$global:OutputEncoding = $script:SgaiUtf8NoBom" in text and "[Console]::InputEncoding = $script:SgaiUtf8NoBom" in text, \
    "lab-common.ps1 must pipe BOM-free UTF-8 to native programs"
assert "New-Object System.Text.UTF8Encoding $false" in text
# Fourth finding: Windows PowerShell 5.1 drops inner double quotes in native arguments, so `tr -d "\r"` became
# `tr -d r` (every letter r deleted: objectClass "invalid per syntax") and "(uid=x)" filters lost their quotes.
# CR removal therefore uses a single-quoted octal code, and every `sh -c` script is escaped by the helper.
CR_STRIP = "tr -d ''\\015''"          # as written inside a PowerShell single-quoted string
assert "function ConvertTo-SgaiNativeArgument" in text and "-replace '(\\\\*)\"', '$1$1\\\"'" in text, \
    "lab-common.ps1 must escape inner double quotes for native arguments"
for rel in ("labs/dc01-identity/run.ps1", "labs/dc01-identity/leaver.ps1"):
    src = (ROOT / rel).read_text(encoding="utf-8-sig")
    assert 'tr -d "\\r"' not in src, f"{rel}: double-quoted \\r does not survive PowerShell 5.1 argument passing"
    for line in src.splitlines():
        if "read -r PW" in line:
            assert CR_STRIP in line.split("read -r PW", 1)[1].split(";", 2)[1], f"{rel}: password read without CR removal: {line.strip()[:90]}"
        if "-f /dev/stdin" in line:
            assert CR_STRIP + " |" in line, f"{rel}: LDIF from stdin without CR removal: {line.strip()[:90]}"
        if "sh -c" in line and "docker exec" in line:
            assert "sh -c (ConvertTo-SgaiNativeArgument $Script)" in line, f"{rel}: docker exec script not escaped: {line.strip()[:90]}"

labs = sorted(p.parent.name for p in (ROOT / "labs").glob("*/docker-compose.yml"))
assert labs, "no lab compose files found"

ps = shutil.which("powershell.exe") or shutil.which("powershell") if os.name == "nt" else None
if ps:
    script = (
        "Set-StrictMode -Version Latest; $ErrorActionPreference = 'Stop'; "
        f". '{COMMON}'; "
        "foreach ($id in @(" + ",".join(f"'{l}'" for l in labs) + ")) { "
        "$f = Get-SgaiLabComposeFile -LabId $id; if (-not (Test-Path $f)) { throw \"missing: $f\" }; "
        "Write-Output (\"OK \" + $id) }; Write-Output ('ROOT ' + (Get-SgaiRepoRoot))"
    )
    r = subprocess.run([ps, "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, f"PowerShell resolution failed: {r.stdout}\n{r.stderr}"
    assert all(f"{l}" in r.stdout for l in labs), r.stdout
    root_line = next(l for l in r.stdout.splitlines() if l.startswith("ROOT "))
    assert Path(root_line[5:].strip()).resolve() == ROOT.resolve(), root_line
    mode = f"runtime check with Windows PowerShell for {len(labs)} labs"
    docker_ok = shutil.which("docker") and subprocess.run(["docker", "info"], capture_output=True, timeout=60).returncode == 0
    if docker_ok:
        # A lab id that never exists: only read-only `docker ... ls` queries run, compose down must be skipped.
        skip = ("Set-StrictMode -Version Latest; $ErrorActionPreference = 'Stop'; "
                f". '{COMMON}'; Invoke-SgaiLabDown -LabId 'zz-path-test-never-created'")
        r = subprocess.run([ps, "-NoProfile", "-NonInteractive", "-Command", skip], capture_output=True, text=True, timeout=120)
        assert r.returncode == 0 and "compose down skipped" in r.stdout, f"down without resources failed: {r.stdout}\n{r.stderr}"
        mode += "; down without resources skipped (read-only docker queries)"
    else:
        mode += "; down-skip runtime check NOT_RUN (Docker not reachable)"
    # Pipe bytes: after loading the helper, text piped to a native program must start without a BOM and keep UTF-8
    # (the receiver here is this Python interpreter, which prints the received bytes as hex).
    reader = "import sys; sys.stdout.write(sys.stdin.buffer.read().hex())"
    pipe = ("Set-StrictMode -Version Latest; $ErrorActionPreference = 'Stop'; "
            f". '{COMMON}'; "
            "$t = '# ' + [char]0x011F + \"`ndn: x\"; "
            f"$t | & '{sys.executable}' -c \"{reader}\"")
    r = subprocess.run([ps, "-NoProfile", "-NonInteractive", "-Command", pipe], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, f"pipe check failed: {r.stdout}\n{r.stderr}"
    received = bytes.fromhex(r.stdout.strip())
    assert not received.startswith(b"\xef\xbb\xbf"), f"BOM still sent to native programs: {received[:8]!r}"
    assert received.startswith("# ğ\ndn: x".encode("utf-8")), f"piped text not sent as UTF-8: {received!r}"
    mode += "; piped text has no BOM and is UTF-8"
    # Argument escaping: scripts with quotes, LDAP filters, \n inside quotes and the octal CR code arrive unchanged.
    samples = ['ldapsearch -x -LLL -D "cn=admin,dc=ad" -b "ou=Users,dc=ad" "(objectClass=inetOrgPerson)" dn',
               'printf "dn: uid=intern\\nchangetype: modify\\n" | tr -d \'\\015\' | ldapmodify -x',
               'echo "a\\\\" b']
    argv_reader = "import sys; sys.stdout.write(sys.argv[1])"
    for sample in samples:
        ps_literal = sample.replace("'", "''")
        cmd = ("Set-StrictMode -Version Latest; $ErrorActionPreference = 'Stop'; "
               f". '{COMMON}'; "
               f"& '{sys.executable}' -c \"{argv_reader}\" (ConvertTo-SgaiNativeArgument '{ps_literal}')")
        r = subprocess.run([ps, "-NoProfile", "-NonInteractive", "-Command", cmd], capture_output=True, text=True, timeout=120)
        assert r.returncode == 0 and r.stdout == sample, f"argument changed on the way to a native program:\nsent {sample!r}\ngot  {r.stdout!r}\n{r.stderr}"
    mode += f"; {len(samples)} quoted scripts reach native programs unchanged"
else:
    mode = "static only (Windows PowerShell not available: runtime resolution NOT_RUN)"
print(f"PASS lab-common.ps1 path resolution, down-skip and pipe encoding ({mode}; no Docker resource created or removed)")
