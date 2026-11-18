"""Phase 21.30 dc01-identity lab content checks (static, offline). Reads labs/dc01-identity/ only."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs" / "dc01-identity"
BASE_DN = "dc=ad,dc=serumayged,dc=test"


def text(rel: str) -> str:
    return (LAB / rel).read_text(encoding="utf-8")


def entries(ldif: str) -> list[dict[str, list[str]]]:
    result = []
    for block in ldif.strip().split("\n\n"):
        record: dict[str, list[str]] = {}
        for line in block.splitlines():
            if line.startswith("#") or not line.strip():
                continue
            key, _, value = line.partition(":")
            record.setdefault(key.strip(), []).append(value.strip())
        if record:
            result.append(record)
    return result


# ---------------------------------------------------------------- seed.ldif
seed = entries(text("ldap/seed.ldif"))
users = [e for e in seed if "inetOrgPerson" in e.get("objectClass", []) and e["dn"][0].endswith(f"ou=Users,{BASE_DN}")]
groups = [e for e in seed if "groupOfNames" in e.get("objectClass", [])]
assert len(users) == 5, f"expected 5 users under ou=Users, found {len(users)}"
assert len(groups) == 6, f"expected 6 groups, found {len(groups)}"
assert all("userPassword" not in e for e in seed), "seed.ldif must not contain userPassword"
data_lines = [line for line in text("ldap/seed.ldif").splitlines() if line.strip() and not line.startswith("#")]
assert not any(line.lower().startswith("userpassword") for line in data_lines), "seed.ldif must not contain a password attribute"

expected_members = {
    "sgai-admins": {"admin"},
    "sgai-ai-engineers": {"ai.engineer"},
    "sgai-devops": {"devops"},
    "sgai-developers": {"developer"},
    "sgai-interns": {"intern"},
    "sgai-vpn-users": {"admin", "ai.engineer", "devops", "developer"},
}
by_cn = {e["cn"][0]: e for e in groups}
assert set(by_cn) == set(expected_members), sorted(by_cn)
for cn, wanted in expected_members.items():
    got = {re.match(r"uid=([^,]+),", m).group(1) for m in by_cn[cn]["member"]}
    assert got == wanted, f"{cn}: members {sorted(got)} != {sorted(wanted)}"

mails = {e["uid"][0]: e.get("mail", [""])[0] for e in users}
assert all(mail == f"{uid}@ad.serumayged.test" for uid, mail in mails.items()), mails
print("PASS seed.ldif: 5 users, 6 groups, membership table matches, no userPassword")

# ---------------------------------------------------------------- disabled OU
disabled = entries(text("ldap/disabled-ou.ldif"))
assert any(e.get("ou") == ["DisabledAccounts"] for e in disabled), "DisabledAccounts OU missing"
print("PASS disabled-ou.ldif defines ou=DisabledAccounts")

# ---------------------------------------------------------------- FreeRADIUS configuration
clients = text("freeradius/clients.conf")
ldap_mod = text("freeradius/mods-available/ldap")
site = text("freeradius/sites-available/default")
for name, content in (("clients.conf", clients), ("mods-available/ldap", ldap_mod), ("sites-available/default", site)):
    # a literal secret would be a quoted value that is not an environment reference
    for match in re.finditer(r"(secret|password)\s*=\s*(['\"]?)([^\s'\"]+)", content, re.IGNORECASE):
        assert match.group(3).startswith("$ENV{") or match.group(3).startswith("$"), (
            f"{name}: literal {match.group(1)} value found"
        )
assert "$ENV{SGAI_RADIUS_CLIENT_SECRET}" in clients, "RADIUS client secret must come from the environment"
assert "$ENV{SGAI_LDAP_BIND_PW}" in ldap_mod, "LDAP bind password must come from the environment"
assert "sgai-vpn-users" in site, "VPN group policy missing from the RADIUS site"
print("PASS FreeRADIUS config: secrets only from environment; sgai-vpn-users policy present")

# ---------------------------------------------------------------- leaver.ps1
leaver = text("leaver.ps1")
for step in ("precheck", "remove-groups", "rotate-password", "move-disabled"):
    assert f"Write-Audit -Step '{step}'" in leaver, f"leaver step missing: {step}"
assert "AUDIT $(Get-Date -Format o) leaver" in leaver or "AUDIT {0} leaver {1} {2} {3}" in leaver, "AUDIT line format missing"
assert "[guid]::NewGuid()" in leaver and "$newPw = $null" in leaver, "leaver password must be random and discarded"
assert "ou=DisabledAccounts" in leaver or "DisabledSuperior" in leaver, "leaver must move the entry to DisabledAccounts"
print("PASS leaver.ps1: four steps, AUDIT lines, random discarded password, DisabledAccounts move")

# ---------------------------------------------------------------- run.ps1 scenarios
run = text("run.ps1")
scenarios = [
    "S1-ldap-inventory", "S2-ldap-bind-ok", "S3-ldap-bind-wrong", "S4-ldap-starttls", "S5-svc-readonly",
    "S6-radius-accept", "S7-radius-reject-group", "S8-radius-reject-password", "S9-leaver",
    "S10-leaver-ldap", "S11-leaver-radius", "S12-others-unaffected", "S13-auth-log",
]
for scenario in scenarios:
    assert f"'{scenario}'" in run, f"scenario missing from run.ps1: {scenario}"
assert "switch ($Mode)" in run and "'all'" in run, "run.ps1 must dispatch up/test/down/all"
print(f"PASS run.ps1 defines {len(scenarios)} scenarios")

print("PASS Phase 21.30 dc01-identity lab content (static)")
