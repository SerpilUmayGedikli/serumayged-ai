import subprocess,sys
from pathlib import Path
r=Path(__file__).parents[2]
assert (r/'automation/ansible/ansible.cfg').is_file()
inv=(r/'automation/ansible/inventory/lab.yml').read_text()
for host in ['SGAI-LNX01','SGAI-WEB01','SGAI-DB01','SGAI-MON01','SGAI-DC01','SGAI-NET01','SGAI-BKP01','SGAI-AI01','SGAI-MLO01','SGAI-CLD01','SGAI-K8S01']: assert host in inv
assert 'gather_facts: false' in (r/'automation/ansible/playbooks/inventory_audit.yml').read_text()
assert 'apply' in (r/'architecture/automation-execution-policy.md').read_text()
print('PASS Phase 09 static automation design')
