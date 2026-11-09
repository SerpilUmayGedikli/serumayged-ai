import subprocess,sys
from pathlib import Path
r=Path(__file__).parents[2]
assert subprocess.run([sys.executable,str(r/'automation/security/validate_security.py')]).returncode==0
assert '10.30.0.0/16' in (r/'architecture/security-architecture.md').read_text()
assert 'MITRE ATLAS' in (r/'architecture/ai-ml-security.md').read_text()
web=(r/'web/nginx/html/index.html').read_text(encoding='utf-8')
assert 'Security &amp; Vulnerability Management' in web
assert 'Security design, not a live SOC.' in web
print('PASS Phase 10 static security design')
