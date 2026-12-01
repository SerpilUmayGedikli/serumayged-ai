#!/usr/bin/env python3
"""Phase 21.27 extractor: deterministic, stdlib only, no LLM, no network.

Reads only:
  - docker/compose/**/docker-compose.yml (tracked files)
  - operations/phase-21/service-registry.json
  - architecture/server-inventory.md (first table = logical server inventory)
  - architecture/architecture-decisions/architecture-decision-register.md (section 1 summary table)

Writes sorted, de-duplicated N-Triples. Running it twice on the same input produces identical bytes.
Rows that cannot be parsed are skipped and listed on stderr; nothing is guessed.

Usage: python extract.py [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ONT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ONT_DIR / "generated" / "sgai-abox.nt"

NS = "https://ontology.serumayged.test/sgai#"
RDF_TYPE = "<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>"
XSD_STRING = "http://www.w3.org/2001/XMLSchema#string"
XSD_BOOLEAN = "http://www.w3.org/2001/XMLSchema#boolean"

REGISTRY = "operations/phase-21/service-registry.json"
INVENTORY = "architecture/server-inventory.md"
REGISTER = "architecture/architecture-decisions/architecture-decision-register.md"


# ----------------------------------------------------------------- minimal YAML subset (block maps/lists, flow [] {}, scalars)

class YamlSubsetError(ValueError):
    pass


def _strip_comment(line: str) -> str:
    quote = None
    for i, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = None
        elif ch in ("'", '"'):
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            return line[:i].rstrip()
    return line.rstrip()


def _split_key(content: str) -> tuple[str, str]:
    quote = None
    for i, ch in enumerate(content):
        if quote:
            if ch == quote:
                quote = None
        elif ch in ("'", '"'):
            quote = ch
        elif ch == ":" and (i + 1 == len(content) or content[i + 1] == " "):
            key = content[:i].strip().strip("'\"")
            return key, content[i + 1:].strip()
    raise YamlSubsetError(f"not a mapping line: {content!r}")


def _is_seq(content: str) -> bool:
    return content == "-" or content.startswith("- ")


def _flow_value(s: str, i: int) -> tuple[object, int]:
    while i < len(s) and s[i] == " ":
        i += 1
    if i >= len(s):
        raise YamlSubsetError("unexpected end in flow value")
    if s[i] in "[{":
        return _flow(s, i)
    if s[i] in "\"'":
        end = s.index(s[i], i + 1)
        return s[i + 1:end], end + 1
    start = i
    while i < len(s) and s[i] not in ",]}":
        i += 1
    return s[start:i].strip(), i


def _flow(s: str, i: int) -> tuple[object, int]:
    if s[i] == "[":
        items: list[object] = []
        i += 1
        while True:
            while s[i] == " ":
                i += 1
            if s[i] == "]":
                return items, i + 1
            value, i = _flow_value(s, i)
            items.append(value)
            while s[i] == " ":
                i += 1
            if s[i] == ",":
                i += 1
            elif s[i] == "]":
                return items, i + 1
            else:
                raise YamlSubsetError("bad flow list")
    mapping: dict[str, object] = {}
    i += 1
    while True:
        while s[i] == " ":
            i += 1
        if s[i] == "}":
            return mapping, i + 1
        if s[i] in "\"'":
            end = s.index(s[i], i + 1)
            key = s[i + 1:end]
            i = end + 1
        else:
            start = i
            while s[i] != ":":
                i += 1
            key = s[start:i].strip()
        while s[i] == " ":
            i += 1
        if s[i] != ":":
            raise YamlSubsetError("bad flow mapping key")
        i += 1
        value, i = _flow_value(s, i)
        mapping[key] = value
        while s[i] == " ":
            i += 1
        if s[i] == ",":
            i += 1
        elif s[i] == "}":
            return mapping, i + 1
        else:
            raise YamlSubsetError("bad flow mapping")


def _inline(text: str) -> object:
    text = text.strip()
    if text[:1] in ("[", "{"):
        value, end = _flow(text, 0)
        if text[end:].strip():
            raise YamlSubsetError(f"trailing text after flow value: {text!r}")
        return value
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1]
    return text


def _parse_map(lines: list[tuple[int, str]], pos: int, indent: int) -> tuple[dict, int]:
    result: dict[str, object] = {}
    while pos < len(lines) and lines[pos][0] == indent and not _is_seq(lines[pos][1]):
        key, rest = _split_key(lines[pos][1])
        pos += 1
        if rest:
            result[key] = _inline(rest)
        elif pos < len(lines) and (lines[pos][0] > indent or (lines[pos][0] == indent and _is_seq(lines[pos][1]))):
            result[key], pos = _parse_node(lines, pos, lines[pos][0])
        else:
            result[key] = None
    return result, pos


def _parse_seq(lines: list[tuple[int, str]], pos: int, indent: int) -> tuple[list, int]:
    result: list[object] = []
    while pos < len(lines) and lines[pos][0] == indent and _is_seq(lines[pos][1]):
        item = lines[pos][1][1:].strip()
        pos += 1
        if not item:
            if pos < len(lines) and lines[pos][0] > indent:
                value, pos = _parse_node(lines, pos, lines[pos][0])
                result.append(value)
            else:
                result.append(None)
            continue
        if re.match(r"^[^\"'\[{][^:]*: ", item) or item.endswith(":"):
            # sequence item that is a mapping ("- subnet: 10.0.0.0/24" plus deeper continuation keys)
            lines[pos - 1] = (indent + 2, item)
            value, pos = _parse_map(lines, pos - 1, indent + 2)
            result.append(value)
            continue
        result.append(_inline(item))
    return result, pos


def _parse_node(lines: list[tuple[int, str]], pos: int, indent: int) -> tuple[object, int]:
    if _is_seq(lines[pos][1]):
        return _parse_seq(lines, pos, indent)
    return _parse_map(lines, pos, indent)


_BLOCK_HEADER = re.compile(r"(?:-|.*?:)\s+([|>])([-+]?)")


def _block_scalar(raw_lines: list[str], start: int, indent: int, style: str, chomp: str) -> tuple[str, int]:
    """Collect a literal (|) or folded (>) block scalar that follows a header line; returns (text, next index)."""
    body: list[str] = []
    pos = start
    while pos < len(raw_lines):
        raw = raw_lines[pos]
        if raw.strip() and len(raw) - len(raw.lstrip(" ")) <= indent:
            break
        body.append(raw.rstrip())
        pos += 1
    while body and not body[-1]:
        body.pop()
    if not body:
        return "", pos
    cut = min(len(b) - len(b.lstrip(" ")) for b in body if b)
    body = [b[cut:] for b in body]
    text = "\n".join(body) if style == "|" else " ".join(b for b in body if b)
    return (text if chomp == "-" else text + "\n"), pos


def parse_compose_subset(text: str) -> dict:
    lines: list[tuple[int, str]] = []
    raw_lines = text.splitlines()
    pos = 0
    while pos < len(raw_lines):
        raw = raw_lines[pos]
        pos += 1
        cleaned = _strip_comment(raw)
        if not cleaned.strip() or cleaned.strip() == "---":
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        if "\t" in cleaned[:indent]:
            raise YamlSubsetError("tab indentation is not supported")
        content = cleaned.strip()
        header = _BLOCK_HEADER.fullmatch(content)
        if header:
            # "key: |", "- |", "key: >-": the block body is kept verbatim (no comment stripping) as one quoted scalar
            value, pos = _block_scalar(raw_lines, pos, indent, header.group(1), header.group(2))
            content = content[:header.start(1)] + '"' + value + '"'
        lines.append((indent, content))
    if not lines:
        return {}
    node, pos = _parse_node(lines, 0, lines[0][0])
    if pos != len(lines):
        raise YamlSubsetError(f"unparsed content from line {pos}")
    if not isinstance(node, dict):
        raise YamlSubsetError("top level is not a mapping")
    return node


# ----------------------------------------------------------------- RDF helpers

def iri(local: str) -> str:
    return f"<{NS}{local}>"


def lit(value: str, datatype: str = XSD_STRING) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r")
    return f'"{escaped}"^^<{datatype}>'


class Graph:
    def __init__(self) -> None:
        self.triples: set[str] = set()

    def add(self, s: str, p: str, o: str) -> None:
        self.triples.add(f"{s} {p} {o} .")

    def typed(self, s: str, cls: str, source: str) -> None:
        self.add(s, RDF_TYPE, iri(cls))
        self.add(s, iri("sourceFile"), lit(source))

    def lines(self) -> list[str]:
        return sorted(self.triples)


# ----------------------------------------------------------------- source readers

def tracked_compose_files() -> list[str]:
    out = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "docker/compose", "labs"],
        capture_output=True, text=True, check=True,
    ).stdout.splitlines()
    return sorted(p for p in out if re.match(r"^(docker/compose/[^/]+|labs/[^/]+)/docker-compose\.yml$", p))


def port_parts(raw: str) -> tuple[str, str, str] | None:
    if "${" in raw:
        return "UNRESOLVED", raw, ""
    parts = raw.split(":")
    if len(parts) == 3:
        return parts[0], parts[1], parts[2]
    if len(parts) == 2:
        return "0.0.0.0", parts[0], parts[1]
    if len(parts) == 1:
        return "0.0.0.0", "ephemeral", parts[0]
    return None


def registry_match(entries: list[dict], compose_rel: str, service: str) -> list[dict]:
    word = re.compile(rf"\b{re.escape(service)}\b")
    matched = []
    for entry in entries:
        commands = f"{entry.get('start', '')} {entry.get('stop', '')}"
        if compose_rel in commands and word.search(commands):
            matched.append(entry)
    return matched


def add_compose(g: Graph, rel: str, text: str, entries: list[dict], skipped: list[str]) -> None:
    doc = parse_compose_subset(text)
    # docker/compose/<dir>/... -> <dir>; labs/<lab-id>/... -> labs/<lab-id> (service IRI: sgai:service/labs/<lab-id>/<svc>)
    is_lab = rel.startswith("labs/")
    directory = rel.split("/")[1] if is_lab else rel.split("/")[2]
    svc_path = f"labs/{directory}" if is_lab else directory
    services = doc.get("services") or {}
    top_networks = doc.get("networks") or {}
    top_volumes = doc.get("volumes") or {}

    for name, definition in top_networks.items():
        definition = definition or {}
        net_name = str(definition.get("name", name))
        net = iri(f"network/{net_name}")
        g.typed(net, "Network", rel)
        g.add(net, iri("networkName"), lit(net_name))
        g.add(net, iri("isInternal"), lit("true" if str(definition.get("internal")) == "true" else "false", XSD_BOOLEAN))

    for name, definition in top_volumes.items():
        definition = definition or {}
        vol_name = str(definition.get("name", name))
        vol = iri(f"volume/{vol_name}")
        g.typed(vol, "Volume", rel)
        g.add(vol, iri("volumeName"), lit(vol_name))

    for svc, sdef in services.items():
        sdef = sdef or {}
        if sdef.get("x-sgai-role") == "external-client":
            # external test clients are not infrastructure: no ontology node
            continue
        svc_iri = iri(f"service/{svc_path}/{svc}")
        g.typed(svc_iri, "Service", rel)
        g.add(svc_iri, iri("serviceName"), lit(svc))

        image = sdef.get("image")
        if isinstance(image, str):
            ref, _, tag = image.rpartition(":")
            if not ref or "/" in tag:
                ref, tag = image, ""
            img = iri(f"image/{image}")
            g.typed(img, "ContainerImage", rel)
            g.add(img, iri("imageRef"), lit(ref))
            g.add(img, iri("imageTag"), lit(tag))
            g.add(svc_iri, iri("usesImage"), img)

        # host-published ports
        for index, raw in enumerate(sdef.get("ports") or [], start=1):
            if isinstance(raw, dict):
                host_ip = str(raw.get("host_ip", "0.0.0.0"))
                host_port = str(raw.get("published", ""))
                container_port = str(raw.get("target", ""))
            else:
                parsed = port_parts(str(raw))
                if parsed is None:
                    skipped.append(f"{rel}: unparseable port {raw!r} on {svc}")
                    continue
                host_ip, host_port, container_port = parsed
            port = iri(f"port/{svc}/{index}")
            g.typed(port, "PortBinding", rel)
            g.add(port, iri("hostIp"), lit(host_ip))
            g.add(port, iri("hostPort"), lit(host_port))
            g.add(port, iri("containerPort"), lit(container_port))
            g.add(svc_iri, iri("hasPortBinding"), port)

        # network attachments
        networks = sdef.get("networks") or []
        names = list(networks.keys()) if isinstance(networks, dict) else list(networks)
        for key in names:
            definition = top_networks.get(key) or {}
            net_name = str(definition.get("name", key))
            net = iri(f"network/{net_name}")
            g.add(svc_iri, iri("attachedTo"), net)

        # named volumes only (bind mounts are paths, not Docker volumes)
        for mount in sdef.get("volumes") or []:
            source = str(mount).split(":", 1)[0]
            if source in top_volumes:
                vol_name = str((top_volumes.get(source) or {}).get("name", source))
                g.add(svc_iri, iri("mountsVolume"), iri(f"volume/{vol_name}"))

        # depends_on
        for target in (sdef.get("depends_on") or {}):
            if target in services:
                g.add(svc_iri, iri("dependsOn"), iri(f"service/{svc_path}/{target}"))

        if is_lab:
            # labs: hostedOn comes from the x-sgai-server field of the lab compose file (no registry for labs)
            server = sdef.get("x-sgai-server")
            if server:
                g.add(svc_iri, iri("hostedOn"), iri(f"server/{server}"))
            else:
                skipped.append(f"{rel}: service '{svc}' has no x-sgai-server; hostedOn not written")
            continue

        # hostedOn: only from the service registry; no match means no triple (a finding, not a guess)
        matches = registry_match(entries, rel, svc)
        if len(matches) == 1:
            g.add(svc_iri, iri("hostedOn"), iri(f"server/{matches[0]['logical_server']}"))
        elif len(matches) > 1:
            raise RuntimeError(f"registry is ambiguous for {rel} service {svc}")
        else:
            skipped.append(f"{rel}: service '{svc}' is not named in any service-registry.json start/stop command; hostedOn not written")


def add_inventory(g: Graph, text: str, skipped: list[str]) -> None:
    lines = text.splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if line.startswith("| Server | Purpose"))
    except StopIteration:
        raise RuntimeError("server inventory table not found")
    for line in lines[start + 2:]:
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        server_id = cells[0]
        if not re.fullmatch(r"SGAI-[A-Z0-9]+", server_id):
            skipped.append(f"{INVENTORY}: non-server row skipped: {server_id!r}")
            continue
        node = iri(f"server/{server_id}")
        g.typed(node, "LogicalServer", INVENTORY)
        g.add(node, iri("serverId"), lit(server_id))


def add_registry(g: Graph, text: str) -> list[dict]:
    data = json.loads(text)
    return data.get("services", [])


def add_adrs(g: Graph, text: str, skipped: list[str]) -> None:
    summary = text.split("\n## 2.", 1)[0]
    for line in summary.splitlines():
        if not line.startswith("| ADR-P21-"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        adr_id = cells[0]
        match = re.match(r"^\W*([A-Z_]+)", cells[-1])
        if not re.fullmatch(r"ADR-P21-\d{3}", adr_id) or not match:
            skipped.append(f"{REGISTER}: unparseable ADR row {adr_id!r}")
            continue
        node = iri(f"adr/{adr_id}")
        g.typed(node, "ArchitectureDecision", REGISTER)
        g.add(node, iri("adrId"), lit(adr_id))
        g.add(node, iri("adrStatus"), lit(match.group(1)))


# ----------------------------------------------------------------- build

def build(skipped: list[str]) -> list[str]:
    g = Graph()
    registry_text = (ROOT / REGISTRY).read_text(encoding="utf-8")
    entries = add_registry(g, registry_text)
    add_inventory(g, (ROOT / INVENTORY).read_text(encoding="utf-8"), skipped)
    for rel in tracked_compose_files():
        add_compose(g, rel, (ROOT / rel).read_text(encoding="utf-8"), entries, skipped)
    add_adrs(g, (ROOT / REGISTER).read_text(encoding="utf-8"), skipped)
    return g.lines()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    skipped: list[str] = []
    lines = build(skipped)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")
    print(f"wrote {len(lines)} triples to {args.out.name}")
    for item in skipped:
        print(f"SKIPPED {item}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
