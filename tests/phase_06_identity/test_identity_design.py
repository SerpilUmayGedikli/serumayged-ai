import json,subprocess,sys
from pathlib import Path
r=Path(__file__).parents[2]
assert subprocess.run([sys.executable,str(r/'identity/tools/validate_identity_plan.py')]).returncode==0
for p in ['architecture/identity-architecture.md','architecture/active-directory-design.md','architecture/domain-topology.md','architecture/ad-platform-comparison.md','architecture/identity-authentication.md','architecture/identity-security.md','architecture/linux-ad-integration.md','architecture/active-directory-dns.md','architecture/identity-audit.md','architecture/privileged-access-management.md','identity/organizational-units.md','identity/agdlp-design.md','identity/group-policy-design.md','identity/service-account-design.md']:
 assert (r/p).is_file(),p
data=json.loads((r/'identity/config/identity-plan.json').read_text());assert data['domain']=='ad.serumayged.test' and len(set(data['groups']))==len(data['groups']);assert {'Workstations','DisabledAccounts','TestLab'}.issubset(data['ous'])
linux_design=(r/'architecture/linux-ad-integration.md').read_text(); assert 'Domain Admins' in linux_design and 'do not automatically receive root/sudo' in linux_design
assert all(x in (r/'identity/group-policy-design.md').read_text() for x in ['Application Control','Security Baseline','pilot','rollback'])
assert all(x in (r/'architecture/identity-authentication.md').read_text() for x in ['search base','trust chain','time synchronization'])
assert 'PostgreSQL roles separate from AD users' in (r/'identity/service-account-design.md').read_text()
print('PASS Phase 06 offline identity design')
