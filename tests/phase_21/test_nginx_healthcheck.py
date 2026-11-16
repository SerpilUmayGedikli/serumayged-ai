"""Offline Phase 21.5 regression test for audit finding H1 (web healthcheck vs Nginx virtual hosts).

Static only: parses the Compose file and the Nginx configuration text. Nginx and Docker are not run, so this
proves consistency of the configuration, not behaviour of a real server.
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
NGINX = ROOT / "web/nginx"
compose = yaml.safe_load((ROOT / "docker/compose/web/docker-compose.yml").read_text(encoding="utf-8"))


def server_blocks(text: str) -> list[dict]:
    """Very small brace-matching parser for `server { ... }` blocks in this repository's configs."""
    blocks, i = [], 0
    while True:
        m = re.compile(r"(?m)^\s*server\s*\{").search(text, i)
        if not m:
            return blocks
        depth, j = 1, m.end()
        while depth:
            depth += {"{": 1, "}": -1}.get(text[j], 0)
            j += 1
        body = text[m.end():j - 1]
        i = j
        blocks.append({
            "names": [n for line in re.findall(r"server_name\s+([^;]+);", body) for n in line.split()],
            "listen": re.findall(r"listen\s+([^;]+);", body),
            "body": body,
        })


blocks = []
for conf in sorted((NGINX / "conf.d").glob("*.conf")):
    blocks += server_blocks(conf.read_text(encoding="utf-8"))
assert blocks, "no server blocks parsed"

# --- healthcheck command (as Docker will execute it) -------------------------------------------------
check = compose["services"]["nginx"]["healthcheck"]["test"]
assert isinstance(check, list) and check[0] == "CMD", "exec form expected (no shell, no quoting ambiguity)"
assert check[1] == "wget", "BusyBox wget ships in nginx:alpine; curl does not"
assert "--header" in check, "healthcheck must send an explicit Host header"
host_header = check[check.index("--header") + 1]
m = re.fullmatch(r"Host: ([a-z0-9.-]+)", host_header)
assert m, host_header
host = m.group(1)
url = next(a for a in check if a.startswith("http://"))
um = re.fullmatch(r"http://127\.0\.0\.1:(\d+)(/\S*)", url)
assert um, url
port, path = um.group(1), um.group(2)
assert "-q" in check and "/dev/null" in check, "output must be discarded"
assert "nginx" in compose["services"]["nginx"]["image"] and "alpine" in compose["services"]["nginx"]["image"], "BusyBox assumption needs the alpine image"

# --- the Host selects a real virtual host that defines the path --------------------------------------
matching = [b for b in blocks if host in b["names"]]
assert len(matching) == 1, f"Host {host} must match exactly one server block, got {len(matching)}"
target = matching[0]
assert any(l.split()[0] == port for l in target["listen"]), f"{host} server does not listen on {port}"
assert not any("default_server" in l for l in target["listen"]), "health host must not be the default server"
assert re.search(r"location\s*=\s*" + re.escape(path) + r"\s*\{[^}]*return\s+200", target["body"]), f"{path} must return 200 on {host}"

# --- the intentional 444 behaviour is preserved --------------------------------------------------------
defaults = [b for b in blocks if any("default_server" in l for l in b["listen"])]
assert len(defaults) == 1 and re.search(r"return\s+444\s*;", defaults[0]["body"]), "default_server must keep `return 444`"
assert defaults[0]["names"] == ["_"]
assert not any(host in b["names"] for b in defaults)

# A request without the header (Host: 127.0.0.1:8080) matches no named server -> falls to the 444 default.
all_names = {n for b in blocks for n in b["names"]}
assert "127.0.0.1" not in all_names and "localhost" not in all_names, "unknown Host handling must not be loosened"

# --- unchanged design points ---------------------------------------------------------------------------
web = next(b for b in blocks if "web.ad.serumayged.test" in b["names"])
assert re.search(r"if \(\$request_method !~ \^\(GET\|HEAD\)\$\)\s*\{\s*return 405", web["body"])
assert compose["services"]["nginx"]["ports"] == ["127.0.0.1:8088:8080"]
assert str(compose["services"]["nginx"]["image"]).endswith("1.27.5-alpine")
print(f"PASS Phase 21.5 H1 healthcheck: Host '{host}' -> {path} on :{port}; default_server 444 intact (static, Nginx not run)")
