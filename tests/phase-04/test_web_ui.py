#!/usr/bin/env python3
"""Offline UI structure checks; does not start Nginx or a browser."""
from pathlib import Path
import re

root = Path(__file__).parents[2]
html = (root / "web/nginx/html/index.html").read_text(encoding="utf-8")
css_path = root / "web/nginx/html/assets/site.css"
js_path = root / "web/nginx/html/assets/site.js"
css = css_path.read_text(encoding="utf-8")
js = js_path.read_text(encoding="utf-8")
conf = (root / "web/nginx/conf.d/web.conf").read_text(encoding="utf-8")

assert css_path.is_file() and js_path.is_file()
assert 'href="/assets/site.css"' in html and 'src="/assets/site.js" defer' in html
assert '<meta name="viewport"' in html and 'SERUMAYGED AI Technologies' in html
for section in ['overview', 'infrastructure', 'ai-research', 'systems', 'lab-status']:
    assert f'id="{section}"' in html
for server in ['SGAI-LNX01', 'SGAI-WEB01', 'SGAI-DB01', 'SGAI-MON01', 'SGAI-AI01', 'SGAI-MLO01']:
    assert server in html
for label in ['PLANNED', 'DESIGNED', 'LAB', 'Static demonstration', 'Not deployed']:
    assert label in html
assert 'skip-link' in html and 'aria-expanded="false"' in html and 'aria-controls="nav-links"' in html
assert 'system-ui' in css and '@media(max-width:760px)' in css and 'prefers-reduced-motion:reduce' in css
assert 'root /usr/share/nginx/html;' in conf and 'try_files $uri $uri/ =404;' in conf
assert not re.search(r'https?://', html + css + js)
print('PASS web UI static structure, asset paths, accessibility and local-only policy')
