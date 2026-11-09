import subprocess,sys,re
from pathlib import Path
root=Path(__file__).parents[2]
assert subprocess.run([sys.executable,str(root/'database/tools/validate_database_design.py')]).returncode==0
for f in ['database/security/roles-and-permissions.md','database/security/role-matrix.md','database/schema/README.md','database/schema/erd.md','database/schema/migrations/README.md','database/backup/README.md','database/monitoring/README.md'] : assert (root/f).is_file(),f
roles=(root/'database/security/roles-and-permissions.md').read_text(); assert 'app_runtime' in roles and 'superuser' in roles and 'no CREATE/ALTER/DROP' in roles
for sql in (root/'database/monitoring/queries').glob('*.sql'):
 text=sql.read_text().upper(); assert text.lstrip().startswith('--') and 'SELECT' in text and not any(x in text for x in ['INSERT','UPDATE','DELETE','DROP','ALTER','CREATE'])
assert 'DRY-RUN' in (root/'database/backup/backup-plan.sh').read_text()
compose=(root/'docker/compose/database/docker-compose.yml').read_text(); assert 'postgres:16.6-alpine' in compose and 'ports:' not in compose and 'internal: true' in compose and 'healthcheck:' in compose and 'memory: 1G' in compose
assert (root/'database/schema/migrations/001_initial_schema.sql').is_file()
network=(root/'architecture/database-network-security.md').read_text(); assert 'VLAN 50' in network and '10.30.50.10' in network and 'Nginx' in network
iam=(root/'identity/service-account-design.md').read_text(); assert 'PostgreSQL roles remain separate from AD users' in iam
print('PASS Phase 05 database design')
