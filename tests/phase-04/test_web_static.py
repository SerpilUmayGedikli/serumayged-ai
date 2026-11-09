#!/usr/bin/env python3
from pathlib import Path
import re
root=Path(__file__).parents[2]; nginx=root/'web/nginx'; compose=root/'docker/compose/web/docker-compose.yml'
required=['nginx.conf','conf.d/default.conf','conf.d/web.conf','conf.d/health.conf','snippets/security-headers.conf','snippets/proxy-headers.conf','snippets/ssl-params.conf','html/index.html']
for f in required: assert (nginx/f).is_file(),f
main=(nginx/'nginx.conf').read_text(); default=(nginx/'conf.d/default.conf').read_text(); web=(nginx/'conf.d/web.conf').read_text(); sec=(nginx/'snippets/security-headers.conf').read_text(); ssl=(nginx/'snippets/ssl-params.conf').read_text(); yml=compose.read_text()
assert 'include /etc/nginx/conf.d/*.conf;' in main and 'server_tokens off;' in main
assert 'default_server' in default and 'return 444' in default
assert len(re.findall(r'server_name web\.ad\.serumayged\.test',web))==1 and 'app.ad.serumayged.test api.ad.serumayged.test' in web and 'return 503' in web
for header in ['X-Content-Type-Options','X-Frame-Options','Referrer-Policy','Content-Security-Policy']: assert header in sec
assert 'Strict-Transport-Security' not in sec and 'TLSv1.2 TLSv1.3' in ssl and 'TLSv1.0' not in ssl
assert 'if ($request_method !~ ^(GET|HEAD)$)' in web
assert 'name: sgai-web-lab' in yml and 'sgai_web_net' in yml and '127.0.0.1:8088:8080' in yml and 'read_only: true' in yml and 'cap_drop: ["ALL"]' in yml and ':latest' not in yml
assert '54321' not in yml and '54322' not in yml and '54323' not in yml and '54324' not in yml and '54327' not in yml
print('PASS Phase 04 static Nginx/Compose checks')
