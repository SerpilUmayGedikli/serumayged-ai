"""Offline Phase 21.20 regression tests for the SGAI-WEB01 health_check and rollback record (Phase 21.17 checks 14-29).

Static only: reads `operations/phase-21/service-registry.json`, `docs/operations/phase-21-rollback-guide.md`,
`docker/compose/web/docker-compose.yml` and `web/nginx/conf.d/health.conf`. Negative cases run on in-memory copies; no
repository file is written. No Docker daemon, Nginx, network or container is used.

What this proves: the registry entry and the written rollback procedure are complete and consistent with the Nginx and
Compose configuration, and no step of the procedure is a destructive command.
What it does NOT prove (NOT_RUN): that the healthcheck works in the real nginx:1.27.5-alpine image, that any rollback
command behaves as described, that port 8088 is freed, or that logs are captured. No rollback step was ever executed.

Checks 1-13 of Phase 21.17 (Loki) are covered by test_loki_retention_config.py and are not repeated here.
"""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
REGISTRY_FILE = "operations/phase-21/service-registry.json"
GUIDE_FILE = "docs/operations/phase-21-rollback-guide.md"
WEB_COMPOSE_FILE = "docker/compose/web/docker-compose.yml"
HEALTH_CONF_FILE = "web/nginx/conf.d/health.conf"
COMPOSE_PREFIX = "docker compose -f docker/compose/web/docker-compose.yml"
SECTION_TITLE = "SGAI-WEB01 (nginx and portal)"
PROTECTED_PORTS = ("54321", "54322", "54323", "54324", "54327")
# Destructive patterns that must never appear as a runnable command in the procedure (Phase 21.17 definition plus the
# Phase 21.20 minimum list).
FORBIDDEN = {
    "docker compose down -v": re.compile(r"docker\s+compose\b.*\bdown\b.*(\s-v\b|\s--volumes\b)"),
    "docker volume rm": re.compile(r"docker\s+volume\s+rm\b"),
    "docker system prune": re.compile(r"docker\s+system\s+prune\b"),
    "docker volume prune": re.compile(r"docker\s+volume\s+prune\b"),
    "any docker prune": re.compile(r"docker\s+(\w+\s+)?prune\b"),
    "rm -rf": re.compile(r"\brm\s+-(rf|fr|r\s+-f|f\s+-r)\b"),
    "git reset --hard / git clean": re.compile(r"git\s+(reset\s+--hard|clean\b)"),
}
# A code span is a warning, not a command, when the sentence before it contains a negation.
NEGATION = re.compile(r"\b(never|no|not|without|do not|don't)\b", re.I)


class DuplicateKey(ValueError):
    pass


def no_duplicates(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise DuplicateKey(f"duplicate JSON key {key!r}")
        seen[key] = value
    return seen


def load_json_text(text: str):
    return json.loads(text, object_pairs_hook=no_duplicates)


def read(rel: str) -> str:
    path = ROOT / rel
    if not path.is_file():
        raise FileNotFoundError(f"required file not found: {rel}")
    return path.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------------------------------------
# Markdown structure: section by heading level, steps by number
# ---------------------------------------------------------------------------------------------------------
def section(text: str, title: str, level: int) -> str | None:
    """Body of the heading `title` at `level` up to the next heading of the same or a higher level."""
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        m = re.match(r"^(#{1,6})\s+(.*?)\s*$", line)
        if not m:
            continue
        depth = len(m.group(1))
        if start is None:
            if depth == level and m.group(2) == title:
                start = i + 1
        elif depth <= level:
            return "\n".join(lines[start:i])
    return "\n".join(lines[start:]) if start is not None else None


def steps(body: str) -> list[dict]:
    """Numbered list items: number, bold title, full text (continuation lines included)."""
    items, current = [], None
    for line in body.splitlines():
        m = re.match(r"^(\d+)\.\s+(.*)$", line)
        if m:
            current = {"number": int(m.group(1)), "text": m.group(2)}
            t = re.match(r"\*\*(.+?)\*\*", m.group(2))
            current["title"] = t.group(1).strip(" .:") if t else ""
            items.append(current)
        elif current is not None and (line.startswith("   ") or line.startswith("\t")):
            current["text"] += "\n" + line.strip()
        elif current is not None and line.strip() == "":
            continue
        else:
            current = None
    return items


def code_spans(text: str) -> list[tuple[str, bool]]:
    """(code, is_warning) for every inline code span and fenced block; warning = negated in its sentence."""
    out = []
    for block in re.findall(r"```[^\n]*\n(.*?)```", text, re.S):
        out.extend((ln.strip(), False) for ln in block.splitlines() if ln.strip())
    stripped = re.sub(r"```.*?```", "", text, flags=re.S)
    for m in re.finditer(r"`([^`]+)`", stripped):
        before = stripped[: m.start()]
        sentence = re.split(r"(?<=[.!?:;])\s+|\n\s*[-*]\s+|\n\d+\.\s+", before)[-1]   # clause = text since . ! ? : ;
        out.append((m.group(1), bool(NEGATION.search(sentence))))
    return out


def slug(title: str) -> str:
    return re.sub(r"[^a-z0-9 -]", "", title.lower()).strip().replace(" ", "-")


# ---------------------------------------------------------------------------------------------------------
# Rules (one message per violation, prefixed with the Phase 21.17 check number)
# ---------------------------------------------------------------------------------------------------------
def registry_errors(registry, compose, health_conf: str, guide: str) -> list[str]:
    errors: list[str] = []
    services = registry.get("services") if isinstance(registry, dict) else None
    if not isinstance(services, list):
        return ["[14] registry: 'services' list missing"]
    web = [s for s in services if isinstance(s, dict) and s.get("id") == "sgai-web-nginx"]
    if len(web) != 1:
        return [f"[14] registry: exactly one SGAI-WEB01 entry (id sgai-web-nginx) required, found {len(web)}"]
    web = web[0]
    if web.get("logical_server") != "SGAI-WEB01":
        errors.append(f"[14] logical_server must be 'SGAI-WEB01', found {web.get('logical_server')!r}")
    for key in ("health_check", "start", "stop", "rollback", "rollback_procedure"):
        value = web.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"[14/16/17] field '{key}' must be a non-empty string, found {value!r}")
    if web.get("ports") != [8088]:
        errors.append(f"[14] ports must be [8088], found {web.get('ports')!r}")
    if web.get("approval_required") is not True:
        errors.append(f"[16] approval_required must be boolean true, found {web.get('approval_required')!r}")

    # 14: health_check names the virtual host from health.conf, the path and the container port
    m = re.search(r"server_name\s+([^;\s]+)\s*;", health_conf)
    host = m.group(1) if m else None
    hc = web.get("health_check") if isinstance(web.get("health_check"), str) else ""
    if host is None:
        errors.append("[14] health.conf: server_name not found")
    elif f"Host: {host}" not in hc:
        errors.append(f"[14] health_check must name the header 'Host: {host}', found {hc!r}")
    if "/healthz" not in hc or "8080" not in hc:
        errors.append(f"[14] health_check must name /healthz on port 8080, found {hc!r}")
    # 15: the same Host header is sent by the Compose healthcheck
    try:
        test = compose["services"]["nginx"]["healthcheck"]["test"]
    except (KeyError, TypeError):
        test = None
    if not isinstance(test, list) or host is None or f"Host: {host}" not in test:
        errors.append(f"[15] Compose healthcheck must send 'Host: {host}', found {test!r}")
    # 16: stop/rollback scoped to the nginx service, no volume deletion or prune
    stop, rollback = str(web.get("stop", "")), str(web.get("rollback", ""))
    if not stop.startswith(COMPOSE_PREFIX) or not stop.endswith(" stop nginx"):
        errors.append(f"[16] stop must be '{COMPOSE_PREFIX} stop nginx', found {stop!r}")
    if " stop nginx" not in rollback:
        errors.append(f"[16] rollback must stop only the nginx service, found {rollback!r}")
    if "prune" in rollback or re.search(r"(?<!never )-v\b", rollback) or "volume rm" in rollback:
        errors.append(f"[16] rollback must not delete volumes or prune, found {rollback!r}")
    if "down" in rollback and "never -v" not in rollback:
        errors.append("[16] rollback mentions down without the 'never -v' limit")
    # 17: rollback_procedure points to the existing guide and to its WEB01 section anchor
    proc = str(web.get("rollback_procedure", ""))
    path, _, anchor = proc.partition("#")
    if path != GUIDE_FILE:
        errors.append(f"[17] rollback_procedure must point to {GUIDE_FILE}, found {path!r}")
    elif not (ROOT / path).is_file():
        errors.append(f"[17] rollback_procedure file does not exist: {path}")
    if anchor != slug(SECTION_TITLE) or section(guide, SECTION_TITLE, 2) is None:
        errors.append(f"[17] rollback_procedure anchor must be #{slug(SECTION_TITLE)} of an existing '## {SECTION_TITLE}' section, found #{anchor}")
    return errors


STEP_RULES = {  # number: (check id, required keywords in title or text (lower case), needs a compose command)
    1: (21, ("log", "outside the repository"), True),
    2: (22, ("compose file",), True),
    3: (23, ("stop", "stop nginx"), True),
    4: (24, ("port", "8088") + PROTECTED_PORTS, False),
    5: (25, ("approval", " down", "-v"), True),
    6: (26, ("image", "approval"), False),
    7: (27, ("verify", "sgai-web-nginx", "sgai_web_net"), False),
    8: (28, ("8088", "log file", "supabase"), True),
    9: (29, ("git", "approval", "git revert"), False),
}


def guide_errors(guide: str) -> list[str]:
    errors: list[str] = []
    web = section(guide, SECTION_TITLE, 2)
    if web is None:
        return [f"[21-29] guide: section '## {SECTION_TITLE}' missing"]
    limits = section(web, "Safety limits", 3)
    body = section(web, "Rollback steps", 3)
    if body is None:
        return ["[21-29] guide: '### Rollback steps' missing under the WEB01 section"]
    # 18: the three forbidden commands are named as forbidden (warnings) in the safety limits
    warned = {c for c, warn in code_spans(limits or "") if warn}
    for name in ("docker compose down -v", "docker volume prune", "docker system prune"):
        if name not in warned:
            errors.append(f"[18] safety limits must name '{name}' as forbidden")
    # 19 and the Phase 21.20 minimum list: no forbidden pattern as a runnable command anywhere in the WEB01 section
    for code, warn in code_spans(web):
        if warn:
            continue
        for label, rx in FORBIDDEN.items():
            if rx.search(code):
                errors.append(f"[19] forbidden command '{label}' appears as a runnable command: {code!r}")
    # 20: every runnable docker compose command names the web Compose file
    for code, warn in code_spans(web):
        if not warn and re.match(r"docker\s+compose\b", code) and not code.startswith(COMPOSE_PREFIX):
            errors.append(f"[20] Compose command without '-f docker/compose/web/docker-compose.yml': {code!r}")
    # 21-29: nine steps, numbered 1..9 in order, each with a title, a command and its specific content
    items = steps(body)
    numbers = [s["number"] for s in items]
    if numbers != list(range(1, 10)):
        errors.append(f"[21-29] rollback steps must be numbered 1..9 in order, found {numbers}")
    for s in items:
        rule = STEP_RULES.get(s["number"])
        if rule is None:
            continue
        check_id, words, compose = rule
        label = f"[{check_id}] step {s['number']}"
        if not s["title"]:
            errors.append(f"{label}: bold step title missing")
        spans = [c for c, warn in code_spans(s["text"]) if not warn]
        if not spans:
            errors.append(f"{label} ({s['title'] or 'untitled'}): no command / verification code span")
        low = s["text"].lower()
        for w in words:
            if w not in low:
                errors.append(f"{label} ({s['title'] or 'untitled'}): required content '{w.strip()}' missing")
        if compose and not any(c.startswith(COMPOSE_PREFIX) for c in spans):
            errors.append(f"{label} ({s['title'] or 'untitled'}): no command with '{COMPOSE_PREFIX}'")
    by_number = {s["number"]: s for s in items}
    if 3 in by_number and not any(c == f"{COMPOSE_PREFIX} stop nginx" for c, w in code_spans(by_number[3]["text"]) if not w):
        errors.append("[23] step 3 must run exactly 'stop nginx' on the web Compose file")
    if 5 in by_number and not any(c == f"{COMPOSE_PREFIX} down" for c, w in code_spans(by_number[5]["text"]) if not w):
        errors.append("[25] step 5 must use plain 'down' (no options) on the web Compose file")
    titles = [s["title"].lower() for s in items]
    if len(titles) >= 9 and not (titles.index(next(t for t in titles if "log" in t)) == 0 and "stop" in titles[2]):
        errors.append("[21/23] logs must be saved (step 1) before the service is stopped (step 3)")
    return errors


# ---------------------------------------------------------------------------------------------------------
# 1. Real repository files
# ---------------------------------------------------------------------------------------------------------
texts = {rel: read(rel) for rel in (REGISTRY_FILE, GUIDE_FILE, WEB_COMPOSE_FILE, HEALTH_CONF_FILE)}
REGISTRY = load_json_text(texts[REGISTRY_FILE])            # rejects duplicate keys and invalid JSON
COMPOSE = yaml.safe_load(texts[WEB_COMPOSE_FILE])
HEALTH = texts[HEALTH_CONF_FILE]
GUIDE = texts[GUIDE_FILE]
real = registry_errors(REGISTRY, COMPOSE, HEALTH, GUIDE) + guide_errors(GUIDE)
assert not real, "SGAI-WEB01 health_check / rollback record violations:\n- " + "\n- ".join(real)
assert len(steps(section(section(GUIDE, SECTION_TITLE, 2), "Rollback steps", 3))) == 9

# ---------------------------------------------------------------------------------------------------------
# 2. Negative cases (in memory only). Each must fail with a message naming its check / field / step.
# ---------------------------------------------------------------------------------------------------------
covered: set[int] = set()


def expect(errors: list[str], needle: str, name: str, ids: tuple[int, ...]) -> None:
    assert errors, f"negative case not detected: {name}"
    assert any(needle in e for e in errors), f"negative case {name}: no message mentions {needle!r}: {errors}"
    covered.update(ids)


def web_entry(reg):
    return next(s for s in reg["services"] if s["id"] == "sgai-web-nginx")


def reg_case(fn):
    reg = copy.deepcopy(REGISTRY)
    fn(reg)
    return registry_errors(reg, COMPOSE, HEALTH, GUIDE)


REGISTRY_CASES = [
    ("health_check removed", lambda r: web_entry(r).pop("health_check"), "health_check", (14,)),
    ("health_check wrong type", lambda r: web_entry(r).update(health_check=200), "health_check", (14,)),
    ("health_check empty", lambda r: web_entry(r).update(health_check=""), "health_check", (14,)),
    ("health_check without Host header", lambda r: web_entry(r).update(health_check="GET /healthz on 8080"), "Host: health.ad.serumayged.test", (14,)),
    ("health_check wrong host", lambda r: web_entry(r).update(health_check="GET http://127.0.0.1:8080/healthz with header 'Host: web.ad.serumayged.test'"), "Host: health.ad.serumayged.test", (14,)),
    ("health_check wrong path", lambda r: web_entry(r).update(health_check=web_entry(r)["health_check"].replace("/healthz", "/status")), "/healthz", (14,)),
    ("WEB01 entry removed", lambda r: r.update(services=[s for s in r["services"] if s["id"] != "sgai-web-nginx"]), "SGAI-WEB01 entry", (14,)),
    ("wrong logical server", lambda r: web_entry(r).update(logical_server="SGAI-WEB02"), "logical_server", (14,)),
    ("wrong port", lambda r: web_entry(r).update(ports=[8080]), "ports", (14,)),
    ("stop not scoped to nginx", lambda r: web_entry(r).update(stop=COMPOSE_PREFIX + " stop"), "stop must be", (16,)),
    ("rollback removed", lambda r: web_entry(r).pop("rollback"), "rollback", (16,)),
    ("rollback empty", lambda r: web_entry(r).update(rollback="  "), "rollback", (16,)),
    ("rollback wrong type", lambda r: web_entry(r).update(rollback=["stop"]), "rollback", (16,)),
    ("rollback with down -v", lambda r: web_entry(r).update(rollback=COMPOSE_PREFIX + " stop nginx; down -v"), "must not delete volumes", (16,)),
    ("rollback with prune", lambda r: web_entry(r).update(rollback=web_entry(r)["rollback"] + "; docker system prune"), "prune", (16,)),
    ("rollback down without limit", lambda r: web_entry(r).update(rollback=COMPOSE_PREFIX + " stop nginx, then down"), "never -v", (16,)),
    ("approval flag false", lambda r: web_entry(r).update(approval_required=False), "approval_required", (16,)),
    ("rollback_procedure removed", lambda r: web_entry(r).pop("rollback_procedure"), "rollback_procedure", (17,)),
    ("rollback_procedure wrong file", lambda r: web_entry(r).update(rollback_procedure="docs/operations/missing.md#sgai-web01-nginx-and-portal"), "rollback_procedure must point", (17,)),
    ("rollback_procedure wrong anchor", lambda r: web_entry(r).update(rollback_procedure=GUIDE_FILE + "#rollback"), "anchor", (17,)),
]
for name, fn, needle, ids in REGISTRY_CASES:
    expect(reg_case(fn), needle, name, ids)

bad_compose = copy.deepcopy(COMPOSE)
bad_compose["services"]["nginx"]["healthcheck"]["test"] = [x for x in bad_compose["services"]["nginx"]["healthcheck"]["test"] if not str(x).startswith("Host:")]
expect(registry_errors(REGISTRY, bad_compose, HEALTH, GUIDE), "[15]", "Compose healthcheck without Host header", (15,))
expect(registry_errors(REGISTRY, COMPOSE, HEALTH.replace("health.ad.serumayged.test", "other.ad.serumayged.test"), GUIDE), "[14]", "health.conf host changed", (14, 15))
expect(registry_errors(REGISTRY, COMPOSE, HEALTH, GUIDE.replace("## " + SECTION_TITLE, "## SGAI-WEB01")), "anchor", "guide section renamed", (17,))

STEP_LINES = {n: next(ln for ln in GUIDE.splitlines() if ln.startswith(f"{n}. ")) for n in range(1, 10)}


def guide_case(fn) -> list[str]:
    return guide_errors(fn(GUIDE))


def drop_step(text: str, n: int) -> str:
    lines = text.splitlines(keepends=True)
    i = next(k for k, ln in enumerate(lines) if ln.startswith(f"{n}. "))
    j = i + 1
    while j < len(lines) and lines[j].startswith("   "):
        j += 1
    return "".join(lines[:i] + lines[j:])


def swap(text: str, a: int, b: int) -> str:
    la, lb = STEP_LINES[a], STEP_LINES[b]
    return text.replace(la, "\0A").replace(lb, la).replace("\0A", lb)


def renumber(text: str, n: int, new: int) -> str:
    return text.replace(STEP_LINES[n], f"{new}." + STEP_LINES[n][len(str(n)) + 1:])


def strip_code(text: str, n: int) -> str:
    """Remove every code span (the command / verification part) from step n, continuation lines included."""
    lines = text.splitlines(keepends=True)
    i = next(k for k, ln in enumerate(lines) if ln.startswith(f"{n}. "))
    j = i + 1
    while j < len(lines) and lines[j].startswith("   "):
        j += 1
    return "".join(lines[:i] + [re.sub(r"`[^`]*`", "", ln) for ln in lines[i:j]] + lines[j:])


def append_to_step(text: str, n: int, extra: str) -> str:
    return text.replace(STEP_LINES[n], STEP_LINES[n] + extra)


GUIDE_CASES = [
    ("down -v added as a command", lambda t: append_to_step(t, 5, f" Then run `{COMPOSE_PREFIX} down -v`."), "docker compose down -v", (19,)),
    ("docker volume rm added", lambda t: append_to_step(t, 7, " Clean up with `docker volume rm sgai_web_data`."), "docker volume rm", (19,)),
    ("rm -rf added", lambda t: append_to_step(t, 1, " Afterwards `rm -rf ./logs`."), "rm -rf", (19,)),
    ("system prune in a code block", lambda t: t.replace("### Rollback steps\n", "### Rollback steps\n\n```\ndocker system prune -f\n```\n"), "docker system prune", (19,)),
    ("volume prune added", lambda t: append_to_step(t, 8, " Finally `docker volume prune`."), "docker volume prune", (19,)),
    ("git reset --hard as a command", lambda t: append_to_step(t, 9, " Or simply `git reset --hard HEAD~1`."), "git reset --hard", (19,)),
    ("safety warning for down -v removed", lambda t: t.replace("`docker compose down -v`, ", ""), "docker compose down -v", (18,)),
    ("safety warning for system prune removed", lambda t: t.replace("`docker system prune`, ", ""), "docker system prune", (18,)),
    ("compose step without -f", lambda t: t.replace(f"`{COMPOSE_PREFIX} stop nginx`", "`docker compose stop nginx`"), "[20]", (20, 23)),
    ("step 1 removed", lambda t: drop_step(t, 1), "numbered 1..9", (21,)),
    ("step 2 removed", lambda t: drop_step(t, 2), "numbered 1..9", (22,)),
    ("steps 3 and 4 swapped", lambda t: swap(t, 3, 4), "numbered 1..9", (23, 24)),
    ("steps 1 and 3 swapped", lambda t: swap(t, 1, 3), "numbered 1..9", (21, 23)),
    ("step number 5 skipped", lambda t: renumber(t, 5, 6), "numbered 1..9", (25,)),
    ("step 6 removed", lambda t: drop_step(t, 6), "numbered 1..9", (26,)),
    ("step 7 removed", lambda t: drop_step(t, 7), "numbered 1..9", (27,)),
    ("step 8 removed", lambda t: drop_step(t, 8), "numbered 1..9", (28,)),
    ("step 9 removed", lambda t: drop_step(t, 9), "numbered 1..9", (29,)),
    ("tenth step added", lambda t: t.replace(STEP_LINES[9], STEP_LINES[9] + "\n10. **Delete everything:** `docker image ls`."), "numbered 1..9", (29,)),
    ("step 1 code removed", lambda t: strip_code(t, 1), "[21] step 1", (21,)),
    ("step 1 without 'outside the repository'", lambda t: t.replace("Save the logs outside the repository.", "Save the logs."), "outside the repository", (21,)),
    ("step 2 code removed", lambda t: strip_code(t, 2), "[22] step 2", (22,)),
    ("step 3 stops everything", lambda t: t.replace(f"`{COMPOSE_PREFIX} stop nginx`", f"`{COMPOSE_PREFIX} stop`"), "[23]", (23,)),
    ("step 4 code removed", lambda t: strip_code(t, 4), "[24] step 4", (24,)),
    ("step 4 protected port dropped", lambda t: t.replace("`54321`, ", ""), "54321", (24,)),
    ("step 5 without approval", lambda t: t.replace("only with separate, explicit approval", "now"), "approval", (25,)),
    ("step 5 down with options", lambda t: t.replace(f"`{COMPOSE_PREFIX} down` with", f"`{COMPOSE_PREFIX} down --rmi all` with"), "[25]", (25,)),
    ("step 6 code removed", lambda t: strip_code(t, 6), "[26] step 6", (26,)),
    ("step 6 without approval", lambda t: t.replace("only with separate approval, by its exact name", "by its exact name"), "approval", (26,)),
    ("step 7 code removed", lambda t: strip_code(t, 7), "[27] step 7", (27,)),
    ("step 8 code removed", lambda t: strip_code(t, 8), "[28] step 8", (28,)),
    ("step 8 without Supabase check", lambda t: t.replace("Supabase/fitlog containers and ports unchanged", "done"), "supabase", (28,)),
    ("step 9 code removed", lambda t: strip_code(t, 9), "[29] step 9", (29,)),
    ("step 9 without approval", lambda t: t.replace("and with the user's approval, ", ""), "approval", (29,)),
    ("step 3 title removed", lambda t: t.replace("**Stop only the WEB01 service:**", "Stop only the WEB01 service:"), "title missing", (23,)),
    ("WEB01 section heading level changed", lambda t: t.replace("## " + SECTION_TITLE, "### " + SECTION_TITLE), "missing", tuple(range(21, 30))),
    ("rollback steps heading removed", lambda t: t.replace("### Rollback steps", "Rollback steps"), "Rollback steps", tuple(range(21, 30))),
]
for name, fn, needle, ids in GUIDE_CASES:
    expect(guide_case(fn), needle, name, ids)

# warnings must not be counted as commands: the real guide names forbidden commands only in negated sentences
warnings = [c for c, w in code_spans(section(GUIDE, SECTION_TITLE, 2)) if w]
assert "docker compose down -v" in warnings and "git reset --hard" in warnings, warnings
assert code_spans("Never use `docker system prune`.") == [("docker system prune", True)]
assert code_spans("Then run `docker system prune`.") == [("docker system prune", False)]

# integrity: duplicate key, broken syntax, missing file
dup = texts[REGISTRY_FILE].replace('"schema_version": 1,', '"schema_version": 1,\n  "schema_version": 2,', 1)
assert dup != texts[REGISTRY_FILE]
for bad, exc_type, needle in ((dup, DuplicateKey, "duplicate JSON key 'schema_version'"),
                              (texts[REGISTRY_FILE].replace('"services": [', '"services": [,', 1), json.JSONDecodeError, "")):
    try:
        load_json_text(bad)
    except exc_type as exc:
        assert needle in str(exc), exc
    else:
        raise AssertionError(f"registry loader accepted invalid JSON ({needle or 'syntax error'})")
missing_rel = REGISTRY_FILE.replace(".json", "-missing.json")   # built at run time: not a repository path literal
try:
    read(missing_rel)
except FileNotFoundError as exc:
    assert missing_rel in str(exc)
else:
    raise AssertionError("missing file was not reported")

missing = set(range(14, 30)) - covered
assert not missing, f"Phase 21.17 checks without a negative case: {sorted(missing)}"

# the test read the files only: contents are unchanged
for rel, text in texts.items():
    assert read(rel) == text, f"{rel} changed during the test"
negatives = len(REGISTRY_CASES) + 3 + len(GUIDE_CASES) + 3
print(f"PASS Phase 21.20 SGAI-WEB01 health_check and rollback record checks 14-29 ({negatives} negative cases; static, no rollback run)")
