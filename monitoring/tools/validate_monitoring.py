import json,sys
from pathlib import Path
r=Path(__file__).parents[2]; errors=[]
for p in (r/'monitoring/dashboards').glob('*.json'):
 try: assert json.loads(p.read_text())['title']
 except Exception: errors.append(str(p))
for f in ['monitoring/config/prometheus.yml','monitoring/config/loki.yml','monitoring/config/alerts.yml','docker/compose/monitoring/docker-compose.yml']:
 if not (r/f).is_file(): errors.append(f)
compose=(r/'docker/compose/monitoring/docker-compose.yml').read_text()
# Phase 21.24: exactly one published port, Grafana on loopback only; no 0.0.0.0 and no :latest.
if compose.count('ports:') != 1 or '"127.0.0.1:3000:3000"' not in compose or '0.0.0.0' in compose or ':latest' in compose or 'internal: true' not in compose: errors.append('compose security')
print('VALID' if not errors else 'INVALID '+','.join(errors));sys.exit(bool(errors))
