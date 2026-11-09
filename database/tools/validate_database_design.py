#!/usr/bin/env python3
"""Offline checks for SGAI database design; never connects to PostgreSQL."""
from pathlib import Path
import re, sys
ROOT=Path(__file__).parents[2]
compose=(ROOT/'docker/compose/database/docker-compose.yml').read_text()
errors=[]
for token in ['name: sgai-db-lab','image: postgres:16.6-alpine','sgai_db_data','sgai_db_net','internal: true','healthcheck:','memory: 1G']:
    if token not in compose: errors.append('missing '+token)
if re.search(r'^\s*ports:',compose,re.M): errors.append('host port must not be published')
if ':latest' in compose: errors.append('unfixed image tag')
if 'SET_ONLY_IN_LOCAL_UNTRACKED_ENV' not in (ROOT/'docker/compose/database/.env.example').read_text(): errors.append('unsafe env placeholder')
print('VALID' if not errors else 'INVALID: '+ '; '.join(errors)); sys.exit(bool(errors))
