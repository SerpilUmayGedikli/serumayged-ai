import subprocess,sys
from pathlib import Path
r=Path(__file__).parents[2]
assert subprocess.run([sys.executable,str(r/'backup/tools/validate_backup_plan.py')]).returncode==0
for s in ['3-2-1','single 1 TB SSD','GitHub']:
 assert s in (r/'architecture/backup-architecture.md').read_text()
assert 'WAL' in (r/'backup/postgresql/README.md').read_text()
assert 'NOT_DEFINED' in (r/'architecture/backup-retention-policy.md').read_text()
print('PASS Phase 08 static backup design')
