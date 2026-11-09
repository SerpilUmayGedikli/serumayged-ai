import subprocess,sys,json
from pathlib import Path
r=Path(__file__).parents[2]
assert subprocess.run([sys.executable,str(r/'monitoring/tools/validate_monitoring.py')]).returncode==0
assert 'Monitoring &amp; Observability' in (r/'web/nginx/html/index.html').read_text(encoding='utf-8')
print('PASS Phase 07 static monitoring design')
