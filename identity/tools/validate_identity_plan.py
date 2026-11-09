#!/usr/bin/env python3
"""Offline validator: reads repository JSON only; never contacts an AD domain."""
import json, re, sys
from pathlib import Path
p=Path(__file__).parents[1]/'config'/'identity-plan.json'; data=json.loads(p.read_text()); errors=[]
if data['domain']!='ad.serumayged.test': errors.append('domain mismatch')
if data['netbios']!='SERUMAYGED': errors.append('NetBIOS mismatch')
if data['dc']['name']!='SGAI-DC01' or data['dc']['vlan']!=20 or data['dc']['ip']!='10.30.20.10': errors.append('DC/network mismatch')
required={'Users','Groups','Computers','Workstations','Servers','ServiceAccounts','Departments','AdministrativeAccounts','DisabledAccounts','TestLab'}
if not required.issubset(data['ous']): errors.append('required OUs missing')
if any(not re.fullmatch(r'GG_[A-Za-z]+(?:_[A-Za-z]+)+',g) for g in data['groups']): errors.append('invalid group name')
print('VALID' if not errors else 'INVALID: '+'; '.join(errors));sys.exit(bool(errors))
