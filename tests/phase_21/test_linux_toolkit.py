"""Offline Phase 21.21 tests for the SGAI-LNX01 Linux administration toolkit (linux/SGAI-LNX01/scripts).

Every tool is executed with fixtures only: a fake /proc directory, fixture passwd/group/sshd_config/sudoers files,
fake `systemctl`, `df`, `stat` and `journalctl` commands placed first in PATH, generated test certificates and
temporary backup directories. Nothing reads or changes the real /etc, /var/log, systemd units or disks, no
network connection is made and no package is installed.

On Windows the tests use Git for Windows' bash. The WSL launcher (C:\\Windows\\System32\\bash.exe) is refused,
so the tests can never start WSL. If no suitable bash exists the test prints NOT_RUN and exits 0.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "linux/SGAI-LNX01/scripts"
NEW_TOOLS = ["server_health", "user_audit", "service_monitor", "disk_alert", "log_analyzer", "security_audit",
             "ssl_checker", "backup", "service_recovery", "sgai-admin"]


def find_bash() -> str | None:
    """Return a bash that is not the WSL launcher."""
    def acceptable(p) -> bool:
        low = str(p).lower()
        return bool(p) and Path(p).is_file() and "system32" not in low and "windowsapps" not in low
    explicit = os.environ.get("SGAI_BASH")
    if explicit:
        return explicit if acceptable(explicit) else None
    if os.name != "nt":
        found = shutil.which("bash")
        return found if acceptable(found) else None
    git = shutil.which("git")
    if git:
        for parent in Path(git).resolve().parents:   # Git for Windows root holds bin/bash.exe (sets up PATH itself)
            candidate = parent / "bin" / "bash.exe"
            if acceptable(candidate) and (parent / "usr" / "bin").is_dir():
                return str(candidate)
    return None


BASH = find_bash()
if BASH is None:
    print("NOT_RUN Phase 21.21 Linux toolkit fixture tests: no bash available (WSL launcher refused by design)")
    sys.exit(0)

TMP = Path(tempfile.mkdtemp(prefix="sgai-toolkit-test-"))
P = lambda p: Path(p).as_posix()   # noqa: E731 - forward-slash paths work in Git Bash, native tools and Linux
results: list[str] = []


def shell_path(p) -> str:
    """PATH entry as bash sees it: /c/Users/... in Git Bash (a drive colon would split PATH), unchanged on Linux."""
    s = Path(p).as_posix()
    if os.name == "nt" and re.match(r"^[A-Za-z]:/", s):
        s = "/" + s[0].lower() + s[2:]
    return s


def write(path: Path, text: str, mode: int | None = None) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))   # LF only
    if mode is not None:
        os.chmod(path, mode)
    return path


def fake_bin(name: str, scripts: dict[str, str]) -> Path:
    d = TMP / "bin" / name
    for cmd, body in scripts.items():
        write(d / cmd, "#!/usr/bin/env bash\n" + body, 0o755)
    return d


def run(tool: str, *args: str, env: dict | None = None, path_dirs: list[Path] | None = None, path_only: Path | None = None):
    full_env = dict(os.environ)
    full_env.update({"SGAI_SYSTEMD_RUNTIME_DIR": P(TMP / "no-systemd"), "SGAI_SSHD_CONFIG": P(TMP / "no-sshd_config"),
                     "LC_ALL": "C", "SGAI_QUIET": "0"})
    full_env.pop("SGAI_ASSUME_UID", None)
    if env:
        full_env.update(env)
    # Fake commands must come first in PATH *inside* bash (Git Bash's launcher prepends its own directories),
    # so PATH is set by a tiny bash prologue and the tool is then executed by the same bash.
    prologue = ""
    if path_dirs:
        full_env["SGAI_TEST_FAKE_PATH"] = ":".join(shell_path(d) for d in path_dirs)
        prologue = 'PATH="$SGAI_TEST_FAKE_PATH:$PATH"; '
    if path_only:
        full_env["SGAI_TEST_FAKE_PATH"] = shell_path(path_only)
        prologue = 'PATH="$SGAI_TEST_FAKE_PATH"; '
    if tool.startswith("-c "):
        cmd = [BASH, "-c", prologue + tool[3:]]
    else:
        cmd = [BASH, "-c", prologue + 'exec "$BASH" "$0" "$@"', P(TOOLS / f"{tool}.sh"), *args]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=full_env, timeout=120)
    return p.returncode, p.stdout, p.stderr


def check(cond: bool, label: str, detail: str = "") -> None:
    assert cond, f"FAIL {label} {detail}"
    results.append(label)


def as_json(out: str, label: str):
    try:
        return json.loads(out)
    except ValueError as exc:
        raise AssertionError(f"FAIL {label}: invalid JSON ({exc}): {out[:400]}") from None


def executable_lines(text: str) -> list[str]:
    """Lines that bash would execute: no comments, no heredoc bodies, quoted strings removed."""
    lines, in_heredoc = [], None
    for line in text.splitlines():
        if in_heredoc:
            if line.strip() == in_heredoc:
                in_heredoc = None
            continue
        m = re.search(r"<<-?'?(\w+)'?", line)
        if m:
            in_heredoc = m.group(1)
        stripped = re.sub(r"'[^']*'", "''", line)
        stripped = re.sub(r'"(?:\\.|[^"\\])*"', '""', stripped)
        stripped = re.sub(r"(^|\s)#.*$", "", stripped)
        if stripped.strip():
            lines.append(stripped)
    return lines


try:
    # -----------------------------------------------------------------------------------------------------
    # 1. Syntax, line endings, help/version, forbidden commands
    # -----------------------------------------------------------------------------------------------------
    all_scripts = sorted((ROOT / "linux/SGAI-LNX01").rglob("*.sh"))
    for s in all_scripts:
        syn = subprocess.run([BASH, "-n", P(s)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        check(syn.returncode == 0, f"bash -n {s.relative_to(ROOT).as_posix()}", syn.stderr)
    for t in NEW_TOOLS + ["common"]:
        raw = (TOOLS / f"{t}.sh").read_bytes()
        check(b"\r" not in raw, f"{t}.sh has LF line endings")
    attributes = (ROOT / ".gitattributes").read_text(encoding="utf-8")
    check(re.search(r"^\*\.sh\s+text\s+eol=lf\s*$", attributes, re.M) is not None, ".gitattributes forces LF for *.sh")
    for t in NEW_TOOLS:
        rc, out, _ = run(t, "--help")
        check(rc == 0 and out.startswith("Usage:") and "Exit codes" in out, f"{t} --help")
        rc, out, _ = run(t, "--version")
        check(rc == 0 and re.match(rf"{re.escape(t)}\.sh \d+\.\d+\.\d+ ", out) is not None, f"{t} --version", out)
        rc, _out, err = run(t, "--definitely-unknown-option")
        check(rc == 64 and "[ERROR]" in err, f"{t} rejects unknown option with 64", f"rc={rc}")
    forbidden = re.compile(r"(^|[\s;|&(])(rm|mkfs(\.\w+)?|dd|fdisk|parted|userdel|usermod|useradd|groupadd|groupdel|gpasswd|passwd|chmod|chown|"
                           r"iptables|nft|ufw|apt|apt-get|dpkg|mount|umount|curl|wget|reboot|shutdown)(\s|$)")
    systemctl_change = re.compile(r"systemctl\s+(start|stop|restart|reload|enable|disable|mask|unmask|reset-failed|kill|isolate)")
    for t in NEW_TOOLS + ["common"]:
        lines = executable_lines((TOOLS / f"{t}.sh").read_text(encoding="utf-8"))
        bad = [ln for ln in lines if forbidden.search(ln) or systemctl_change.search(ln)]
        check(not bad, f"{t}.sh executes no destructive/privileged command", str(bad[:3]))
    user_audit_src = "\n".join(executable_lines((TOOLS / "user_audit.sh").read_text(encoding="utf-8")))
    check("shadow" not in user_audit_src, "user_audit.sh never references the shadow file in executable code")

    # -----------------------------------------------------------------------------------------------------
    # 2. Common library: JSON escaping, masking, dependency check, root detection
    # -----------------------------------------------------------------------------------------------------
    lib = P(TOOLS / "common.sh")
    tricky = 'quote " back \\ tab \t newline \n bell \x07 ünicode'
    rc, out, _ = run("-c " + f'source "{lib}"; sgai_json_str "$X"', env={"X": tricky})
    check(rc == 0 and json.loads(out) == tricky.replace("\x07", ""), "sgai_json_str produces valid JSON", out)
    rc, out, _ = run("-c " + f'source "{lib}"; sgai_require_cmd sh sgai-no-such-command-21-19', env={})
    check(rc == 69, "sgai_require_cmd exits 69 for a missing dependency", f"rc={rc}")
    # Fake secrets are assembled at run time so that no secret-shaped literal is stored in the repository.
    fake_aws, fake_gh, q = "AK" + "IA" + "ABCDEFGHIJKLMNOP", "gh" + "p_" + "0123456789abcdefghijABCDEFGHIJ", chr(34)
    secrets = f"password=hunter2 api_key: AbCd1234XyZ token={q}tok en{q} Authorization: Bearer eyJabc.def.ghi {fake_aws} {fake_gh}"
    rc, out, _ = run("-c " + f'source "{lib}"; printf "%s\\n" "$X" | sgai_mask_secrets', env={"X": secrets})
    for leaked in ("hunter2", "AbCd1234XyZ", "tok en", "eyJabc", "ABCDEFGHIJKLMNOP", "0123456789abcdefghij"):
        check(leaked not in out, f"masking hides {leaked[:6]}...", out)
    check(out.count("***MASKED") >= 5, "masking marks replaced values", out)
    rc, out, _ = run("-c " + f'source "{lib}"; sgai_is_root && echo root || echo user', env={"SGAI_ASSUME_UID": "0"})
    check(out.strip() == "root", "sgai_is_root honours uid 0")

    # -----------------------------------------------------------------------------------------------------
    # 3. server_health
    # -----------------------------------------------------------------------------------------------------
    def proc(name: str, total_kib: int, avail_kib: int) -> Path:
        d = TMP / "proc" / name
        write(d / "meminfo", f"MemTotal: {total_kib} kB\nMemFree: 1000 kB\nMemAvailable: {avail_kib} kB\nCached: 500 kB\nSwapTotal: 2097152 kB\nSwapFree: 1048576 kB\n")
        write(d / "uptime", "93784.12 100.00\n")
        write(d / "loadavg", "0.50 0.40 0.30 1/200 999\n")
        write(d / "cpuinfo", "processor\t: 0\nmodel name\t: Fixture CPU @ 2.0GHz\nprocessor\t: 1\nmodel name\t: Fixture CPU @ 2.0GHz\n")
        return d
    os_release = write(TMP / "os-release", 'PRETTY_NAME="Ubuntu 24.04.3 LTS"\nVERSION_ID="24.04"\n')
    df_ok = write(TMP / "df-ok.txt", "Filesystem Type 1024-blocks Used Available Capacity Mounted on\n"
                  "/dev/sdb ext4 10485760 2097152 8388608 20% /\n/dev/sdc ext4 1048576 524288 524288 50% /mnt/data disk\n"
                  "tmpfs tmpfs 1000 1000 0 100% /run\n")
    df_full = write(TMP / "df-full.txt", "Filesystem Type 1024-blocks Used Available Capacity Mounted on\n/dev/sdb ext4 1000 960 40 96% /\n")
    fake_df = fake_bin("df", {"df": 'printf "%s\\n" "$*" >> "${FAKE_DF_LOG:-/dev/null}"\n'
                              'if [[ $1 == -PT ]]; then cat "$FAKE_DF_PT"; exit 0; fi\n'
                              'path=${@: -1}\n'
                              'pct=$(awk -F"\\t" -v p="$path" \'$1 == p { print $2 }\' "$FAKE_DF_MAP"); pct=${pct:-10}\n'
                              'mnt=$(awk -F"\\t" -v p="$path" \'$1 == p { print $3 }\' "$FAKE_DF_MAP"); mnt=${mnt:-/}\n'
                              'printf "Filesystem 1024-blocks Used Available Capacity Mounted on\\n/dev/sdz1 1000000 %d %d %d%% %s\\n" $((pct*10000)) $(((100-pct)*10000)) "$pct" "$mnt"\n'})
    henv = lambda d, df: {"SGAI_PROC_DIR": P(d), "SGAI_OS_RELEASE": P(os_release), "FAKE_DF_PT": P(df)}  # noqa: E731
    rc, out, _ = run("server_health", "--json", env=henv(proc("ok", 16000000, 8000000), df_ok), path_dirs=[fake_df])
    h = as_json(out, "server_health ok")
    check(rc == 0 and h["status"] == "OK", "server_health OK fixture exits 0", f"rc={rc} {out[:200]}")
    check(h["memory_mib"] == {"total": 15625, "available": 7812, "available_percent": 49}, "server_health memory values", str(h["memory_mib"]))
    check(h["swap_mib"] == {"total": 2048, "used": 1024} and h["uptime_seconds"] == 93784 and h["load_average"] == [0.5, 0.4, 0.3], "server_health swap/uptime/load")
    check(h["cpu"] == {"model": "Fixture CPU @ 2.0GHz", "logical_count": 2} and h["os"]["name"] == "Ubuntu 24.04.3 LTS", "server_health cpu/os")
    check([f["mount"] for f in h["filesystems"]] == ["/", "/mnt/data disk"], "server_health filesystems (tmpfs skipped, mount with space)", str(h["filesystems"]))
    check(h["hostname"] == "hidden" and socket.gethostname() not in out, "server_health hides the hostname by default")
    rc, out, _ = run("server_health", env=henv(proc("ok", 16000000, 8000000), df_ok), path_dirs=[fake_df])
    check(rc == 0 and "Server Health" in out and "Uptime: 1d 2h 3m" in out, "server_health text report", out[:300])
    rc, out, _ = run("server_health", "--json", env=henv(proc("warn", 16000000, 1600000), df_ok), path_dirs=[fake_df])
    check(rc == 1 and as_json(out, "warn")["status"] == "WARNING", "server_health low memory -> WARNING (1)", f"rc={rc}")
    rc, out, _ = run("server_health", "--json", env=henv(proc("crit", 16000000, 400000), df_ok), path_dirs=[fake_df])
    check(rc == 2 and as_json(out, "crit")["status"] == "CRITICAL", "server_health very low memory -> CRITICAL (2)", f"rc={rc}")
    rc, out, _ = run("server_health", "--json", env=henv(proc("ok", 16000000, 8000000), df_full), path_dirs=[fake_df])
    check(rc == 2 and any("96%" in f["message"] for f in as_json(out, "full")["findings"]), "server_health full disk -> CRITICAL", out[:300])
    rc, _out, _ = run("server_health", env={"SGAI_PROC_DIR": P(TMP / "missing-proc")})
    check(rc == 3, "server_health missing /proc data -> UNKNOWN (3)", f"rc={rc}")
    rc, _out, _ = run("server_health", "--disk-warning", "90", "--disk-critical", "80")
    check(rc == 64, "server_health rejects warning >= critical")

    # -----------------------------------------------------------------------------------------------------
    # 4. user_audit
    # -----------------------------------------------------------------------------------------------------
    etc = TMP / "etc"
    write(etc / "passwd", "root:x:0:0:root:/root:/bin/bash\ndaemon:x:1:1:daemon:/usr/sbin:/usr/sbin/nologin\n"
          "alice:x:1000:1000:Alice Realname,,,:/home/alice:/bin/bash\ntoor:x:0:0::/root:/bin/sh\n"
          "bob:x:1001:1001::/home/bob:\ncarol:x:1002:1002::/home/carol:/usr/bin/fish\nsvc:x:998:998::/var/lib/svc:/bin/false\n")
    write(etc / "group", "root:x:0:\nsudo:x:27:alice,carol\nalice:x:1000:\nbob:x:1001:\ncarol:x:1002:\nsvc:x:998:\n")
    write(etc / "shells", "# /etc/shells\n/bin/sh\n/bin/bash\n/usr/bin/bash\n")
    write(etc / "login.defs", "UID_MIN 1000\nUID_MAX 60000\n")
    write(etc / "shadow", "root:SHADOW_HASH_MARKER_2119:19000:0:99999:7:::\n")
    uenv = {"SGAI_PASSWD_FILE": P(etc / "passwd"), "SGAI_GROUP_FILE": P(etc / "group"), "SGAI_SHELLS_FILE": P(etc / "shells"),
            "SGAI_LOGIN_DEFS": P(etc / "login.defs")}
    rc, out, _ = run("user_audit", "--json", env=uenv)
    u = as_json(out, "user_audit")
    check(rc == 2 and u["status"] == "CRITICAL", "user_audit UID 0 duplicate -> CRITICAL (2)", f"rc={rc}")
    check(u["counts"] == {"total": 7, "system": 2, "normal": 3, "uid0": 2}, "user_audit counts system/normal/uid0", str(u["counts"]))
    acc = {a["name"]: a for a in u["accounts"]}
    check(acc["bob"]["shell_state"] == "empty" and acc["carol"]["shell_state"] == "invalid" and acc["daemon"]["shell_state"] == "no-login"
          and acc["alice"]["shell_state"] == "valid", "user_audit shell classification")
    check(acc["alice"]["groups"] == ["alice", "sudo"] and u["admin_groups"] == {"sudo": ["alice", "carol"]}, "user_audit groups and sudo members", str(u["admin_groups"]))
    msgs = " ".join(f["message"] for f in u["findings"])
    check("'toor' has UID 0" in msgs and "'bob' has an empty shell" in msgs and "/usr/bin/fish" in msgs, "user_audit findings", msgs)
    check("SHADOW_HASH_MARKER_2119" not in out and "Alice Realname" not in out, "user_audit prints no hash and no GECOS")
    rc, out, _ = run("user_audit", env=uenv)
    check(rc == 2 and "User Audit" in out and "Alice Realname" not in out, "user_audit text report")
    report = TMP / "out" / "audit.txt"
    report.parent.mkdir(parents=True, exist_ok=True)
    rc, _out, _ = run("user_audit", "--output", P(report), env=uenv)
    check(rc == 2 and report.is_file() and "User Audit" in report.read_text(encoding="utf-8"), "user_audit --output writes only when asked")
    rc, _out, _ = run("user_audit", "--output", P(report), env=uenv)
    check(rc == 73, "user_audit --output refuses to overwrite", f"rc={rc}")
    rc, _out, _ = run("user_audit", env={**uenv, "SGAI_PASSWD_FILE": P(etc / "missing")})
    check(rc == 66, "user_audit missing passwd -> 66")
    clean = write(etc / "passwd-clean", "root:x:0:0:root:/root:/bin/bash\nalice:x:1000:1000::/home/alice:/bin/bash\n")
    rc, out, _ = run("user_audit", "--json", env={**uenv, "SGAI_PASSWD_FILE": P(clean)})
    check(rc == 0 and as_json(out, "clean")["status"] == "OK", "user_audit clean fixture -> OK (sudo members are INFO)", f"rc={rc}")

    # -----------------------------------------------------------------------------------------------------
    # 5. service_monitor and service_recovery (fake systemctl)
    # -----------------------------------------------------------------------------------------------------
    units = TMP / "units"
    write(units / "ssh", "Id=ssh.service\nLoadState=loaded\nActiveState=active\nSubState=running\nUnitFileState=enabled\nStateChangeTimestamp=Mon 2026-11-16 10:00:00 UTC\n")
    write(units / "cron", "Id=cron.service\nLoadState=loaded\nActiveState=inactive\nSubState=dead\nUnitFileState=disabled\nStateChangeTimestamp=\n")
    write(units / "nginx", "Id=nginx.service\nLoadState=loaded\nActiveState=failed\nSubState=failed\nUnitFileState=enabled\nResult=exit-code\nExecMainStatus=1\nNRestarts=3\nStateChangeTimestamp=Mon 2026-11-16 11:00:00 UTC\n")
    write(units / "nginx.service", (units / "nginx").read_text(encoding="utf-8"))
    write(units / "_failed", "nginx.service loaded failed failed A high performance web server\n")
    booted = TMP / "run-systemd-system"
    booted.mkdir(exist_ok=True)
    fake_sd = fake_bin("systemctl", {"systemctl": 'printf "%s\\n" "$*" >> "$FAKE_LOG"\n'
                                     'case $1 in\n'
                                     '  show) f="$FAKE_UNITS/$2"; if [[ -f $f ]]; then cat "$f"; else printf "Id=%s.service\\nLoadState=not-found\\nActiveState=inactive\\n" "$2"; fi ;;\n'
                                     '  list-units) cat "$FAKE_UNITS/_failed" ;;\n'
                                     '  *) exit 1 ;;\n'
                                     'esac\n'})
    sd_log = TMP / "systemctl.log"
    senv = {"SGAI_SYSTEMD_RUNTIME_DIR": P(booted), "FAKE_UNITS": P(units), "FAKE_LOG": P(sd_log)}
    rc, out, _ = run("service_monitor", "ssh", "--json", env=senv, path_dirs=[fake_sd])
    check(rc == 0 and as_json(out, "sm")["services"][0]["state"] == "active", "service_monitor active -> 0", f"rc={rc} {out[:200]}")
    rc, out, _ = run("service_monitor", "ssh", "cron", "--json", env=senv, path_dirs=[fake_sd])
    check(rc == 1 and [s["state"] for s in as_json(out, "sm2")["services"]] == ["active", "inactive"], "service_monitor inactive -> 1", f"rc={rc}")
    rc, out, _ = run("service_monitor", "ssh", "nginx", "ghost", "--json", env=senv, path_dirs=[fake_sd])
    states = [s["state"] for s in as_json(out, "sm3")["services"]]
    check(rc == 2 and states == ["active", "failed", "not-found"], "service_monitor failed/not-found -> 2", f"rc={rc} {states}")
    rc, out, _ = run("service_monitor", "ssh", "nginx", env=senv, path_dirs=[fake_sd])
    check(rc == 2 and "nginx.service" in out and "failed" in out, "service_monitor text report")
    rc, out, _ = run("service_monitor", "ssh", "--json", env={**senv, "SGAI_SYSTEMD_RUNTIME_DIR": P(TMP / "nope")}, path_dirs=[fake_sd])
    check(rc == 3 and as_json(out, "nosd")["systemd"] is False, "service_monitor without systemd -> 3")
    check(run("service_monitor", env=senv, path_dirs=[fake_sd])[0] == 64, "service_monitor requires a unit")
    check(run("service_monitor", "bad;name", env=senv, path_dirs=[fake_sd])[0] == 64, "service_monitor rejects an unsafe unit name")
    rc, out, _ = run("service_recovery", "--failed", "--json", env=senv, path_dirs=[fake_sd])
    plan = as_json(out, "recovery")
    check(rc == 1 and plan["mode"] == "dry-run" and plan["executed_commands"] == [] and plan["plans"][0]["unit"] == "nginx.service", "service_recovery --failed builds a dry-run plan", out[:300])
    cmds = [s["command"] for s in plan["plans"][0]["steps"]]
    check("sudo systemctl restart nginx.service" in cmds and any(c.startswith("sudo nginx -t") for c in cmds), "service_recovery proposes restart and config test")
    rc, out, _ = run("service_recovery", "ssh", "nginx", env=senv, path_dirs=[fake_sd])
    check(rc == 1 and "DRY-RUN" in out and "NOT executed" in out and "unit is active" in out, "service_recovery text plan")
    verbs = {line.split()[0] for line in sd_log.read_text(encoding="utf-8").splitlines() if line.strip()}
    check(verbs <= {"show", "list-units"}, "service_monitor/service_recovery only called systemctl show/list-units", str(verbs))
    write(units / "_failed", "")
    rc, out, _ = run("service_recovery", "--failed", env=senv, path_dirs=[fake_sd])
    check(rc == 0 and "No failed units found" in out, "service_recovery with no failed unit -> 0")
    check(run("service_recovery", "--failed", "nginx", env=senv, path_dirs=[fake_sd])[0] == 64, "service_recovery rejects --failed with units")
    check(run("service_recovery", "nginx", env={**senv, "SGAI_SYSTEMD_RUNTIME_DIR": P(TMP / "nope")}, path_dirs=[fake_sd])[0] == 3, "service_recovery without systemd -> 3")

    # -----------------------------------------------------------------------------------------------------
    # 6. disk_alert (fake df) and one run with the real df on a temporary directory
    # -----------------------------------------------------------------------------------------------------
    d1, d2 = TMP / "d1", TMP / "dir with space"
    d1.mkdir(exist_ok=True); d2.mkdir(exist_ok=True)
    dmap = TMP / "dfmap.tsv"
    def set_map(rows):
        write(dmap, "".join(f"{P(p)}\t{pct}\t{mnt}\n" for p, pct, mnt in rows))
    denv = {"FAKE_DF_MAP": P(dmap)}
    for pct, want in ((50, 0), (85, 1), (95, 2)):
        set_map([(d1, pct, "/srv")])
        rc, out, _ = run("disk_alert", "--path", P(d1), "--warning", "80", "--critical", "90", "--json", env=denv, path_dirs=[fake_df])
        j = as_json(out, f"disk {pct}")
        check(rc == want and j["filesystems"][0]["used_percent"] == pct, f"disk_alert {pct}% -> exit {want}", f"rc={rc}")
    set_map([(d1, 50, "/srv"), (d2, 92, "/mnt/data disk")])
    rc, out, _ = run("disk_alert", "--path", P(d1), "--path", P(d2), "--json", env=denv, path_dirs=[fake_df])
    j = as_json(out, "disk multi")
    check(rc == 2 and j["filesystems"][1]["mount"] == "/mnt/data disk" and j["filesystems"][1]["path"] == P(d2), "disk_alert multiple paths, spaces, worst result", out[:300])
    for bad in (("--warning", "abc"), ("--warning", "101"), ("--warning", "90", "--critical", "90"), ("--critical",)):
        check(run("disk_alert", *bad)[0] == 64, f"disk_alert rejects {' '.join(bad)}")
    check(run("disk_alert", "--path", P(TMP / "missing-dir"))[0] == 66, "disk_alert missing path -> 66")
    rc, out, _ = run("disk_alert", "--path", P(d1), "--json")
    check(rc in (0, 1, 2) and as_json(out, "real df")["filesystems"][0]["used_percent"] is not None, "disk_alert with the real df (read-only)", f"rc={rc}")

    # -----------------------------------------------------------------------------------------------------
    # 7. log_analyzer
    # -----------------------------------------------------------------------------------------------------
    log = write(TMP / "logs" / "app.log",
                "2026-11-16T09:59:00 INFO startup complete\n"
                "2026-11-16T10:00:01 ERROR db connection failed for user=app password=hunter2\n"
                "2026-11-16T10:00:02 ERROR db connection failed for user=app password=hunter3\n"
                "2026-11-16T10:05:00 WARN disk 81% used\n"
                "2026-11-16T10:06:00 WARNING disk 82% used\n"
                f"2026-11-16T11:00:00 CRITICAL kernel oops token={fake_gh}\n"
                "Nov 16 12:00:00 lab sshd[123]: error: Authentication refused: bad ownership\n"
                "Nov 16 12:00:05 lab cron[77]: (root) CMD (run-parts)\n"
                "Authorization: Bearer abcdefghijklmnop.qrstu.vwxyz error\n")
    rc, out, _ = run("log_analyzer", "--file", P(log), "--json")
    la = as_json(out, "log")
    check(rc == 2 and la["levels"] == {"CRITICAL": 1, "ERROR": 4, "WARNING": 2}, "log_analyzer level counts (WARN+WARNING merged)", str(la["levels"]))
    check(la["lines"]["total"] == 9 and la["top_messages"][0]["count"] == 2 and "db connection failed" in la["top_messages"][0]["message"], "log_analyzer most frequent message", str(la["top_messages"][:2]))
    check(any(s["service"] == "sshd" for s in la["errors_by_service"]), "log_analyzer errors by service", str(la["errors_by_service"]))
    for leaked in ("hunter2", "hunter3", "0123456789abcdefghij", "abcdefghijklmnop"):
        check(leaked not in out, f"log_analyzer masks {leaked[:6]}...")
    rc, out, _ = run("log_analyzer", "--file", P(log), "--since", "2026-11-16 10:05", "--until", "2026-11-16T10:59:59", "--json")
    la = as_json(out, "log range")
    check(rc == 1 and la["levels"] == {"CRITICAL": 0, "ERROR": 0, "WARNING": 2} and la["lines"]["untimed_excluded"] == 3, "log_analyzer time range filter", str(la["lines"]))
    rc, out, _ = run("log_analyzer", "--file", P(log))
    check(rc == 2 and "***MASKED" in out and "hunter2" not in out, "log_analyzer text report masks secrets")
    empty = write(TMP / "logs" / "empty.log", "")
    rc, out, _ = run("log_analyzer", "--file", P(empty))
    check(rc == 0 and "The input is empty" in out, "log_analyzer empty file -> 0", f"rc={rc}")
    check(run("log_analyzer", "--file", P(TMP / "logs" / "missing.log"))[0] == 66, "log_analyzer missing file -> 66")
    check(run("log_analyzer", "--file", P(TMP / "logs"))[0] == 66, "log_analyzer directory instead of file -> 66")
    check(run("log_analyzer")[0] == 64, "log_analyzer requires --file or --journal")
    check(run("log_analyzer", "--file", P(log), "--since", "yesterday")[0] == 64, "log_analyzer rejects a non-ISO --since")
    check(run("log_analyzer", "--file", P(log), "--top", "0")[0] == 64, "log_analyzer rejects --top 0")
    jlog = TMP / "journal.log"
    fake_j = fake_bin("journal", {"journalctl": 'printf "%s\\n" "$*" >> "$FAKE_LOG"\ncat "$FAKE_JOURNAL"\n'})
    write(TMP / "journal.txt", "2026-11-16T10:00:00+0300 lab sshd[1]: error: kex failed\n")
    rc, out, _ = run("log_analyzer", "--journal", "--unit", "ssh", "--json", env={"FAKE_LOG": P(jlog), "FAKE_JOURNAL": P(TMP / "journal.txt")}, path_dirs=[fake_j])
    check(rc == 2 and as_json(out, "journal")["source"] == "journal:ssh" and "-u ssh" in jlog.read_text(encoding="utf-8"), "log_analyzer --journal --unit (fake journalctl)")
    if shutil.which("journalctl") and os.name != "nt":
        minimal = TMP / "bin" / "minimal"
        minimal.mkdir(parents=True, exist_ok=True)
        for c in ("bash", "awk", "sed", "sort", "cat", "date", "tr", "grep", "basename", "dirname", "id", "env"):
            src = shutil.which(c)
            if src:
                os.symlink(src, minimal / c)
        rc, _out, _ = run("log_analyzer", "--journal", path_only=minimal)
    else:
        rc, _out, _ = run("log_analyzer", "--journal")
    check(rc == 69, "log_analyzer --journal without journalctl -> 69", f"rc={rc}")

    # -----------------------------------------------------------------------------------------------------
    # 8. security_audit (fixture sshd_config with Include/Match, fake stat for modes)
    # -----------------------------------------------------------------------------------------------------
    ssh = TMP / "ssh"
    write(ssh / "sshd_config.d" / "10-lab.conf", "PasswordAuthentication no\n")
    write(ssh / "sshd_config", "Include sshd_config.d/*.conf\nPermitRootLogin yes\nPasswordAuthentication yes\n# PubkeyAuthentication no\n"
          "Match User backup\n  PermitRootLogin no\n  PermitEmptyPasswords yes\n")
    write(etc / "sudoers", "Defaults env_reset\nroot ALL=(ALL:ALL) ALL\n%sudo ALL=(ALL:ALL) ALL\ndeploy ALL=(ALL) NOPASSWD: ALL\n")
    (etc / "sudoers.d").mkdir(exist_ok=True)
    smap = TMP / "statmap.tsv"
    def set_modes(modes):
        write(smap, "".join(f"{P(p)}\t{m}\n" for p, m in modes.items()))
    fake_stat = fake_bin("stat", {"stat": 'path=${@: -1}\nm=$(awk -F"\\t" -v p="$path" \'$1 == p { print $2 }\' "$FAKE_STAT_MAP")\n[[ -n $m ]] && { echo "$m"; exit 0; }\nexit 1\n'})
    aenv = {**uenv, "SGAI_SSHD_CONFIG": P(ssh / "sshd_config"), "SGAI_SHADOW_FILE": P(etc / "shadow"), "SGAI_SUDOERS": P(etc / "sudoers"),
            "SGAI_SUDOERS_DIR": P(etc / "sudoers.d"), "FAKE_STAT_MAP": P(smap)}
    set_modes({etc / "passwd": "644", etc / "group": "644", etc / "shadow": "640", etc / "sudoers": "440", ssh / "sshd_config": "644"})
    rc, out, _ = run("security_audit", "--json", env=aenv, path_dirs=[fake_stat])
    sa = as_json(out, "security")
    msgs = {f["message"]: f["severity"] for f in sa["findings"]}
    check(rc == 2 and sa["status"] == "CRITICAL", "security_audit PermitRootLogin yes -> CRITICAL", f"rc={rc}")
    check(msgs.get("PermitRootLogin yes: root may log in with a password") == "CRITICAL", "security_audit root login finding")
    check(msgs.get("PasswordAuthentication no") == "INFO", "security_audit first value wins (Include before main file)", str(msgs))
    check(any(m.startswith("PubkeyAuthentication not set") or m.startswith("PubkeyAuthentication") for m in msgs), "security_audit pubkey status")
    check("PermitEmptyPasswords yes" not in msgs and any("Match blocks present" in m for m in msgs), "security_audit stops at Match and reports it")
    check(any("NOPASSWD rule" in m and "deploy" in m for m in msgs) and any("group 'sudo' members" in m for m in msgs), "security_audit sudo findings")
    check(any("world-writable" in f["area"] and "plan only" in f["message"] for f in sa["findings"]), "security_audit world-writable scan is plan-only by default")
    check("SHADOW_HASH_MARKER_2119" not in out, "security_audit never prints shadow content")
    set_modes({etc / "passwd": "666", etc / "group": "644", etc / "shadow": "644", etc / "sudoers": "440", ssh / "sshd_config": "666"})
    rc, out, _ = run("security_audit", "--json", env=aenv, path_dirs=[fake_stat])
    msgs = {f["message"]: f["severity"] for f in as_json(out, "perm")["findings"]}
    check(msgs.get(f"{P(etc / 'passwd')} is group/world-writable (mode 666)") == "CRITICAL"
          and msgs.get(f"{P(etc / 'shadow')} is world-readable (mode 644)") == "CRITICAL"
          and msgs.get(f"{P(ssh / 'sshd_config')} is group/world-writable (mode 666)") == "WARNING", "security_audit permission checks (fake stat)", str(msgs))
    good_ssh = write(ssh / "good_sshd_config", "PermitRootLogin no\nPasswordAuthentication no\nPubkeyAuthentication yes\n")
    write(etc / "sudoers-good", "root ALL=(ALL:ALL) ALL\n%sudo ALL=(ALL:ALL) ALL\n")
    set_modes({etc / "passwd": "644", etc / "group": "644", etc / "shadow": "640", etc / "sudoers-good": "440", good_ssh: "600"})
    rc, out, _ = run("security_audit", "--json", env={**aenv, "SGAI_SSHD_CONFIG": P(good_ssh), "SGAI_SUDOERS": P(etc / "sudoers-good")}, path_dirs=[fake_stat])
    check(rc == 0 and as_json(out, "good")["status"] == "OK", "security_audit hardened fixture -> OK (INFO only)", f"rc={rc} {out[:400]}")
    rc, out, _ = run("security_audit", "--json", env={**aenv, "SGAI_SSHD_CONFIG": P(TMP / "none")}, path_dirs=[fake_stat])
    check(as_json(out, "nossh")["ssh_config_present"] is False, "security_audit without sshd_config reports INFO")
    ww = TMP / "ww"
    write(ww / "open.txt", "x\n")
    os.chmod(ww / "open.txt", 0o666)
    rc, out, _ = run("security_audit", "--json", "--scan-world-writable", P(ww), env=aenv, path_dirs=[fake_stat])
    found = [f for f in as_json(out, "ww")["findings"] if f["area"] == "world-writable"]
    if os.name == "nt":
        check(rc in (0, 1, 2) and found, "security_audit bounded scan runs (POSIX modes not testable on NTFS)")
        results.append("NOTE world-writable detection itself NOT_RUN on Windows (NTFS has no POSIX mode bits)")
    else:
        check(any("open.txt" in f["message"] and f["severity"] == "WARNING" for f in found), "security_audit bounded scan finds a world-writable file", str(found))
    check(run("security_audit", "--scan-world-writable", P(TMP / "missing"))[0] == 64, "security_audit scan of a missing dir -> 64")
    check(run("security_audit", "--max-depth", "99")[0] == 64, "security_audit rejects --max-depth 99")

    # -----------------------------------------------------------------------------------------------------
    # 9. ssl_checker (certificates generated locally; no network)
    # -----------------------------------------------------------------------------------------------------
    real_openssl = shutil.which("openssl")
    if real_openssl:
        cdir = TMP / "certs"
        cdir.mkdir(exist_ok=True)
        def ossl(*a):
            r = subprocess.run([real_openssl, *a], capture_output=True, text=True, cwd=cdir)
            assert r.returncode == 0, r.stderr
        ossl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", "valid.key", "-out", "valid.pem", "-days", "365", "-subj", "/CN=web.ad.serumayged.test")
        ossl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", "soon.key", "-out", "soon.pem", "-days", "20", "-subj", "/CN=soon.ad.serumayged.test")
        ossl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", "urgent.key", "-out", "urgent.pem", "-days", "3", "-subj", "/CN=urgent.ad.serumayged.test")
        ossl("x509", "-in", "valid.pem", "-outform", "DER", "-out", "valid.der")
        (cdir / "newcerts").mkdir(exist_ok=True)
        write(cdir / "index.txt", ""); write(cdir / "serial", "1000\n")
        write(cdir / "ca.cnf", f"[ca]\ndefault_ca = d\n[d]\ndir = {P(cdir)}\ndatabase = $dir/index.txt\nnew_certs_dir = $dir/newcerts\n"
              "serial = $dir/serial\ndefault_md = sha256\npolicy = p\nunique_subject = no\n[p]\ncommonName = supplied\n")
        for name, start, end in (("expired", "20200101000000Z", "20200201000000Z"), ("future", "20900101000000Z", "20910101000000Z")):
            ossl("req", "-new", "-newkey", "rsa:2048", "-nodes", "-keyout", f"{name}.key", "-out", f"{name}.csr", "-subj", f"/CN={name}.ad.serumayged.test")
            ossl("ca", "-batch", "-config", "ca.cnf", "-selfsign", "-keyfile", f"{name}.key", "-in", f"{name}.csr", "-out", f"{name}.pem",
                 "-startdate", start, "-enddate", end, "-notext")
        olog = TMP / "openssl.log"
        fake_o = fake_bin("openssl", {"openssl": f'printf "%s\\n" "$*" >> "$FAKE_LOG"\nexec "{P(real_openssl)}" "$@"\n'})
        oenv = {"FAKE_LOG": P(olog)}
        cases = {"valid.pem": (0, "OK"), "valid.der": (0, "OK"), "soon.pem": (1, "WARNING"), "urgent.pem": (2, "CRITICAL"),
                 "expired.pem": (2, "CRITICAL"), "future.pem": (2, "CRITICAL")}
        for name, (want_rc, want_sev) in cases.items():
            rc, out, _ = run("ssl_checker", "--file", P(cdir / name), "--json", env=oenv, path_dirs=[fake_o])
            c = as_json(out, name)["certificates"][0]
            check(rc == want_rc and c["severity"] == want_sev, f"ssl_checker {name} -> {want_sev}", f"rc={rc} {c}")
        rc, out, _ = run("ssl_checker", "--file", P(cdir / "expired.pem"), "--json", env=oenv, path_dirs=[fake_o])
        c = as_json(out, "expired")["certificates"][0]
        check(c["reason"] == "expired" and c["not_after"] == "2020-02-01T00:00:00Z" and c["days_left"] < 0 and "expired.ad.serumayged.test" in c["subject"], "ssl_checker expired dates and subject", str(c))
        rc, out, _ = run("ssl_checker", "--file", P(cdir / "future.pem"), "--json", env=oenv, path_dirs=[fake_o])
        check(as_json(out, "future")["certificates"][0]["reason"] == "not yet valid", "ssl_checker not-yet-valid certificate")
        rc, out, _ = run("ssl_checker", "--file", P(cdir / "valid.pem"), "--file", P(cdir / "expired.pem"), env=oenv, path_dirs=[fake_o])
        check(rc == 2 and "issuer:" in out and "web.ad.serumayged.test" in out, "ssl_checker several files, text report")
        check(run("ssl_checker", "--file", P(cdir / "valid.key"), env=oenv, path_dirs=[fake_o])[0] == 66, "ssl_checker non-certificate -> 66")
        check(run("ssl_checker", "--file", P(cdir / "missing.pem"))[0] == 66, "ssl_checker missing file -> 66")
        check(run("ssl_checker", "--file", P(cdir / "valid.pem"), "--warning-days", "5", "--critical-days", "9")[0] == 64, "ssl_checker rejects critical >= warning")
        check(run("ssl_checker", "--remote", "bad host!", env=oenv, path_dirs=[fake_o])[0] == 64, "ssl_checker rejects an invalid --remote before connecting")
        check(run("ssl_checker", "--remote", "web.ad.serumayged.test:99999", env=oenv, path_dirs=[fake_o])[0] == 64, "ssl_checker rejects an invalid port")
        check(run("ssl_checker", "--remote", "web.ad.serumayged.test", "--file", P(cdir / "valid.pem"))[0] == 64, "ssl_checker rejects --remote with --file")
        check(run("ssl_checker")[0] == 64, "ssl_checker requires --file or --remote")
        calls = olog.read_text(encoding="utf-8")
        check("s_client" not in calls and "x509" in calls, "ssl_checker local mode never opens a connection (no s_client call)")
        results.append("NOTE ssl_checker --remote connection NOT_RUN by design (no network in this phase)")
    else:
        results.append("NOTE ssl_checker tests NOT_RUN: openssl not installed")

    # -----------------------------------------------------------------------------------------------------
    # 10. backup (temporary directories only)
    # -----------------------------------------------------------------------------------------------------
    src = TMP / "bk" / "project data"
    for rel, body in {"notes.md": "n\n", "sub dir/report.txt": "r\n", "keys/id_ed25519.pub": "pub\n",
                      ".env": "SECRET=1\n", "keys/id_ed25519": "PRIVATE\n", "cert.pem": "PEM\n", "db_secret.txt": "s\n",
                      ".ssh/config": "Host x\n", "fitlog/app.log": "f\n", "api_token.json": "t\n", ".npmrc": "x\n"}.items():
        write(src / rel, body)
    dest = TMP / "bk" / "dest"
    dest.mkdir(parents=True, exist_ok=True)
    before = {p.relative_to(src).as_posix(): p.read_bytes() for p in src.rglob("*") if p.is_file()}
    rc, out, _ = run("backup", "--source", P(src), "--dest", P(dest))
    check(rc == 0 and "DRY-RUN" in out and "3 files" in out and list(dest.iterdir()) == [], "backup dry-run counts 3 files and writes nothing", out)
    check("8 sensitive files/directories excluded" in out, "backup dry-run reports exclusions", out)
    rc, out, _ = run("backup", "--source", P(src), "--dest", P(dest), "--apply")
    archives = sorted(dest.glob("sgai-backup-*.tar.gz"))
    check(rc == 0 and len(archives) == 1 and (archives[0].parent / (archives[0].name + ".sha256")).is_file() and "Result: OK" in out, "backup --apply writes archive + checksum and verifies", out)
    with tarfile.open(archives[0]) as tf:
        names = sorted(n.split("/", 1)[1] if "/" in n else n for n in (m.name.lstrip("./") for m in tf.getmembers()))
    check(names == ["keys/id_ed25519.pub", "notes.md", "sub dir/report.txt"], "backup archive holds only the planned files", str(names))
    check(before == {p.relative_to(src).as_posix(): p.read_bytes() for p in src.rglob("*") if p.is_file()}, "backup leaves the source unchanged")
    rc, out, _ = run("backup", "--verify", P(archives[0]))
    check(rc == 0 and "sha256: OK" in out, "backup --verify OK")
    broken = TMP / "bk" / "broken.tar.gz"
    broken.write_bytes(archives[0].read_bytes()[: len(archives[0].read_bytes()) // 2])
    rc, out, _ = run("backup", "--verify", P(broken))
    check(rc == 2 and "FAILED" in out, "backup --verify detects a truncated archive", f"rc={rc}")
    check(run("backup", "--source", P(src), "--dest", P(TMP / "bk" / "no-dest"))[0] == 73, "backup refuses a missing destination (never created)")
    check(run("backup", "--source", P(TMP / "bk" / "no-src"), "--dest", P(dest))[0] == 66, "backup missing source -> 66")
    check(run("backup", "--source", P(src), "--dest", P(src / "sub dir"))[0] == 73, "backup refuses a destination inside the source")
    check(run("backup", "--source", P(ROOT), "--dest", P(dest))[0] == 73, "backup refuses the repository as source")
    check(run("backup", "--source", P(src / "fitlog"), "--dest", P(dest))[0] == 73, "backup refuses fitlog paths")
    check(run("backup", "--source", "/etc", "--dest", P(dest))[0] == 64, "backup needs --allow-critical for /etc")
    check(run("backup", "--source", P(src))[0] == 64 and run("backup", "--dest", P(dest))[0] == 64, "backup requires --source and --dest")
    check(run("backup", "--verify", P(archives[0]), "--apply")[0] == 64, "backup --verify cannot be combined")
    check(sorted(p.name for p in dest.iterdir()) == sorted([archives[0].name, archives[0].name + ".sha256"]), "backup refusals wrote nothing")

    # -----------------------------------------------------------------------------------------------------
    # 11. sgai-admin (calls the tools; all inputs are fixtures)
    # -----------------------------------------------------------------------------------------------------
    set_modes({etc / "passwd": "644", etc / "group": "644", etc / "shadow": "640", etc / "sudoers-good": "440", good_ssh: "600"})
    set_map([(d1, 50, "/srv")])
    admin_env = {**henv(proc("ok", 16000000, 8000000), df_ok), **senv, **aenv, "SGAI_SSHD_CONFIG": P(good_ssh),
                 "SGAI_SUDOERS": P(etc / "sudoers-good"), "FAKE_DF_MAP": P(dmap)}
    admin_path = [fake_df, fake_sd, fake_stat]
    rc, out, _ = run("sgai-admin", "--json", "--disk-path", P(d1), env=admin_env, path_dirs=admin_path)
    a = as_json(out, "admin")
    check(rc == 0 and a["status"] == "OK" and a["mode"] == "read-only", "sgai-admin all-OK fixtures -> 0", f"rc={rc} {out[:300]}")
    check(set(a["components"]) == {"server_health", "disk_alert", "security_audit", "service_monitor"}
          and a["components"]["service_monitor"]["status"] == "SKIPPED", "sgai-admin components (service monitor skipped without --service)")
    check(a["components"]["server_health"]["report"]["tool"] == "server_health", "sgai-admin embeds component reports")
    rc, out, _ = run("sgai-admin", "--json", "--disk-path", P(d1), "--service", "ssh", "--service", "nginx", env=admin_env, path_dirs=admin_path)
    a = as_json(out, "admin2")
    check(rc == 2 and a["status"] == "CRITICAL" and a["components"]["service_monitor"]["status"] == "CRITICAL", "sgai-admin worst component wins", f"rc={rc}")
    rc, out, _ = run("sgai-admin", "--service", "ssh", "--disk-path", P(d1), env={**admin_env, "SGAI_SYSTEMD_RUNTIME_DIR": P(TMP / "nope")}, path_dirs=admin_path)
    check(rc == 3 and "Overall: UNKNOWN" in out, "sgai-admin text: systemd missing -> UNKNOWN", f"rc={rc} {out}")
    check(socket.gethostname() not in out, "sgai-admin does not print the hostname")
    check(run("sgai-admin", "--warning", "95", "--critical", "90")[0] == 64, "sgai-admin validates thresholds")
    check(run("sgai-admin", "--service", "x;y")[0] == 64, "sgai-admin validates unit names")
    remaining = {line.split()[0] for line in sd_log.read_text(encoding="utf-8").splitlines() if line.strip()}
    check(remaining <= {"show", "list-units"}, "no test run called a state-changing systemctl verb", str(remaining))
finally:
    shutil.rmtree(TMP, ignore_errors=True)

notes = [r for r in results if r.startswith("NOTE")]
for n in notes:
    print(n)
print(f"PASS Phase 21.21 Linux toolkit fixture tests ({len(results) - len(notes)} checks; bash: {'Git Bash' if os.name == 'nt' else 'system bash'}; no system change)")
