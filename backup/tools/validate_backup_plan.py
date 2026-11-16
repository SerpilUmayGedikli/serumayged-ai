import sys
from pathlib import Path
r=Path(__file__).parents[2]; errors=[]
for f in ['architecture/backup-architecture.md','architecture/storage-architecture.md','architecture/disaster-recovery-plan.md','architecture/backup-retention-policy.md','backup/README.md','backup/policies/backup-security.md','backup/postgresql/README.md']:
 if not (r/f).is_file(): errors.append(f)
text=(r/'architecture/backup-architecture.md').read_text()
if '10.30.80.0/24' not in text or '10.30.80.10' not in text or 'PLANNED' not in text: errors.append('network status')
print('VALID' if not errors else 'INVALID '+','.join(errors));sys.exit(bool(errors))
