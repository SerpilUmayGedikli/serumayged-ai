#!/usr/bin/env python3
import copy, json, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).parents[1]; PLAN=ROOT/'config'/'network-plan.json'; TOOL=ROOT/'tools'/'validate_network_plan.py'
def run(path): return subprocess.run([sys.executable,str(TOOL),str(path),'--json'],capture_output=True,text=True)
valid=run(PLAN); assert valid.returncode==0,valid.stderr+valid.stdout; assert json.loads(valid.stdout)['valid']
bad=copy.deepcopy(json.loads(PLAN.read_text())); bad['networks'][1]['cidr']='10.30.10.0/24'; bad['networks'][1]['vlan']=10; bad['networks'][0]['gateway']='10.31.10.1'; bad['networks'][0]['dhcp_pool']='10.30.10.200-10.30.10.100'; bad['firewall_rules'][0]['destination']='Missing Zone'
with tempfile.NamedTemporaryFile('w',suffix='.json',delete=False,encoding='utf-8') as f: json.dump(bad,f); path=Path(f.name)
try:
 result=run(path); report=json.loads(result.stdout); assert result.returncode==1 and len(report['errors'])>=5,report
finally: path.unlink(missing_ok=True)
print('PASS network plan validation: valid and invalid cases')
