import json,sys
from pathlib import Path
r=Path(__file__).parents[2]; errors=[]
for f in ['architecture/security-architecture.md','architecture/threat-model.md','architecture/vulnerability-management.md','architecture/incident-response-plan.md','security/risk-register/synthetic-risks.json']:
 if not (r/f).is_file(): errors.append(f)
try:
 d=json.loads((r/'security/risk-register/synthetic-risks.json').read_text()); assert all(x.get('synthetic') for x in d); assert all(x.get('status') in {'OPEN','IN_PROGRESS','MITIGATED','ACCEPTED','CLOSED','NOT_ASSESSED'} for x in d)
except Exception: errors.append('risk schema')
print('VALID' if not errors else 'INVALID '+','.join(errors));sys.exit(bool(errors))
