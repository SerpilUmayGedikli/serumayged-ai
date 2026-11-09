import json,sys
from pathlib import Path
r=Path(__file__).parents[2]; errors=[]
for p in (r/'monitoring/dashboards').glob('*.json'):
 try: assert json.loads(p.read_text())['title']
 except Exception: errors.append(str(p))
for f in ['monitoring/config/prometheus.yml','monitoring/config/loki.yml','monitoring/config/alerts.yml','docker/compose/monitoring/docker-compose.yml']:
 if not (r/f).is_file(): errors.append(f)
compose=(r/'docker/compose/monitoring/docker-compose.yml').read_text()
if 'ports:' in compose or ':latest' in compose or 'internal: true' not in compose: errors.append('compose security')
print('VALID' if not errors else 'INVALID '+','.join(errors));sys.exit(bool(errors))
