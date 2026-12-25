"""Fast, dependency-free shell tab completion for `dev` (zero Docker calls, zero hardcoded stacks)."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

# Intentionally keep imports lightweight so `dev __complete` stays fast during Tab presses.
_DOCKERLAB_ROOT = Path(os.environ.get("DOCKERLAB_ROOT", str(Path(__file__).resolve().parents[2]))).expanduser()
_DEFAULT_TEMPLATES = _DOCKERLAB_ROOT / "templates"
_DEFAULT_REGISTRY = Path(os.environ.get("DOCKERLAB_REGISTRY", str(Path.home() / ".dockerlab" / "projects.json"))).expanduser()
_PHP_EXT_MANIFEST = _DOCKERLAB_ROOT / "infrastructure" / "php" / "manifests" / "extensions.json"
_PHP_VER_MANIFEST = _DOCKERLAB_ROOT / "infrastructure" / "php" / "manifests" / "versions.json"
_IMAGE_POLICY_PATH = _DOCKERLAB_ROOT / "infrastructure" / "image-policy.json"
_TAGS_CACHE_DIR = Path(os.environ.get("DOCKERLAB_CACHE_DIR", str(Path.home() / ".dockerlab" / "cache" / "tags"))).expanduser()

GLOBAL_FLAGS = ["-h", "--help", "-V", "--version", "--no-color"]
REPEATABLE_FLAGS = {"--extra-port", "--profile"}

# Exact implemented flags per command/subcommand (kept strictly aligned with cli/dev).
COMMAND_FLAGS: dict[str, list[str]] = {
    "create": [
        "--port", "--extra-port", "--dir", "--runtime-version", "--app-version", "--web", "--web-tag",
        "--db", "--database", "--db-version", "--mode", "--tools", "--no-start", "--dry-run", "-h", "--help",
    ],
    "adopt": [
        "--name", "--branch", "--stack", "--spec", "--dir", "--copy", "--move",
        "--db", "--database", "--db-version", "--web", "--web-tag", "--runtime-version",
        "--port", "--extra-port", "--profile", "--import-db", "--install-deps",
        "--no-env-sync", "--tools", "--no-start", "--dry-run", "--yes", "-h", "--help",
    ],
    "register": ["-h", "--help"],
    "start": ["--tools", "-h", "--help"],
    "stop": ["-h", "--help"],
    "restart": ["-h", "--help"],
    "archive": ["--dump-db", "-h", "--help"],
    "restore": ["--restore-db", "--no-start", "-h", "--help"],
    "delete": ["--runtime-only", "--purge-all", "--confirm", "-h", "--help"],
    "sync": ["-h", "--help"],
    "snapshot": ["-h", "--help"],
    "snapshot create": ["--label", "-h", "--help"],
    "snapshot list": ["-h", "--help"],
    "snapshot restore": ["--confirm", "-h", "--help"],
    "snapshot delete": ["--confirm", "-h", "--help"],
    "service": ["-h", "--help"],
    "service list": ["-h", "--help"],
    "service add": ["-h", "--help"],
    "service remove": ["--force", "-h", "--help"],
    "images": ["-h", "--help"],
    "images tags": ["--refresh", "--limit", "--json", "-h", "--help"],
    "web": ["-h", "--help"],
    "web switch": ["--tag", "-h", "--help"],
    "upgrade": ["--tag", "--version", "--force", "-h", "--help"],
    "list": ["--state", "--stack", "-h", "--help"],
    "status": ["-h", "--help"],
    "logs": ["--tail", "-h", "--help"],
    "exec": ["-h", "--help"],
    "run": ["-h", "--help"],
    "stacks": ["-h", "--help"],
    "infra": ["-h", "--help"],
    "infra up": ["--tools", "--postgres", "-h", "--help"],
    "infra down": ["-h", "--help"],
    "infra status": ["-h", "--help"],
    "php": ["-h", "--help"],
    "php list": ["-h", "--help"],
    "php enable": ["-h", "--help"],
    "php disable": ["-h", "--help"],
    "php check": ["-h", "--help"],
    "cleanup": ["--dry-run", "--execute", "--containers", "--networks", "--dangling-images", "--unused-images", "-h", "--help"],
    "clean": ["--dry-run", "--execute", "--containers", "--networks", "--dangling-images", "--unused-images", "-h", "--help"],
    "help": ["-h", "--help"],
    "guide": ["--list", "--all", "--pager", "-h", "--help"],
    "completion": ["-h", "--help"],
}

SUBCOMMANDS: dict[str, list[str]] = {
    "infra": ["up", "down", "status"],
    "images": ["tags"],
    "web": ["switch"],
    "php": ["list", "enable", "disable", "check"],
    "snapshot": ["create", "list", "restore", "delete"],
    "service": ["list", "add", "remove"],
    "completion": ["bash", "zsh"],
}

_MANAGED_SERVICES = ["redis"]

PROJECT_COMMANDS = {
    "start", "stop", "restart", "archive", "restore", "delete", "sync",
    "status", "logs", "exec", "run",
}

STATE_PRIORITY: dict[str, tuple[str, ...]] = {
    "restore": ("archived", "stopped", "configured", "running"),
    "stop": ("running",),
    "restart": ("running", "stopped"),
    "logs": ("running", "stopped"),
    "exec": ("running",),
    "start": ("stopped", "configured", "archived", "running"),
}

_LIST_STATES = ["running", "stopped", "archived", "configured"]


def _templates_dir() -> Path:
    override = os.environ.get("DOCKERLAB_TEMPLATES_DIR")
    return Path(override).expanduser() if override else _DEFAULT_TEMPLATES


def _load_adapters() -> dict[str, dict[str, Any]]:
    base = _templates_dir()
    out: dict[str, dict[str, Any]] = {}
    if not base.is_dir():
        return out
    for child in sorted(base.iterdir()):
        manifest = child / "adapter.json"
        if child.is_dir() and manifest.is_file():
            try:
                data = json.loads(manifest.read_text(encoding="utf-8"))
                stack = str(data.get("stack") or child.name)
                data["stack"] = stack
                data["_dir"] = str(child)
                out[stack] = data
            except Exception:
                continue
    return out


def _load_projects() -> dict[str, dict[str, Any]]:
    reg_path = _DEFAULT_REGISTRY
    if not reg_path.is_file():
        return {}
    try:
        raw = json.loads(reg_path.read_text(encoding="utf-8"))
        projs = raw.get("projects")
        return projs if isinstance(projs, dict) else {}
    except Exception:
        return {}


def _ordered_project_names(projects: dict[str, dict[str, Any]], cmd: str | None = None, *, runtime_filter: str | None = None, adapters: dict[str, dict[str, Any]] | None = None) -> list[str]:
    names: list[str] = []
    for pname, meta in projects.items():
        if runtime_filter and adapters is not None:
            st = str(meta.get("stack") or "")
            rt_name = str(((adapters.get(st) or {}).get("default_runtime") or {}).get("name") or "")
            if rt_name != runtime_filter:
                continue
        names.append(pname)
    prio = STATE_PRIORITY.get(cmd or "", ())
    if not prio:
        return sorted(names)
    rank = {st: i for i, st in enumerate(prio)}
    return sorted(names, key=lambda n: (rank.get(str(projects[n].get("state") or ""), len(prio)), n))


def _load_snapshot_ids(entry: dict[str, Any]) -> list[str]:
    sdir = Path(str(entry.get("path") or "")) / ".dockerlab" / "snapshots"
    if not sdir.is_dir():
        return []
    ids: list[str] = []
    try:
        for mp in sdir.glob("*.meta.json"):
            ids.append(mp.name[:-10])
    except Exception:
        return []
    return sorted(ids, reverse=True)


def _load_policy_services() -> list[str]:
    if not _IMAGE_POLICY_PATH.is_file():
        return []
    try:
        data = json.loads(_IMAGE_POLICY_PATH.read_text(encoding="utf-8"))
        return sorted(str(k) for k in (data.get("services") or {}).keys())
    except Exception:
        return []


def _load_cached_tags(service: str) -> list[str]:
    """Read local tag cache only (zero HTTP, zero Docker)."""
    cp = _TAGS_CACHE_DIR / f"{service.strip().lower()}.json"
    if not cp.is_file():
        return []
    try:
        data = json.loads(cp.read_text(encoding="utf-8"))
        return [str(t["name"] if isinstance(t, dict) else t) for t in (data.get("tags") or []) if t]
    except Exception:
        return []


def _project_webserver(entry: dict[str, Any]) -> str:
    cfg_path = Path(str(entry.get("path") or "")) / "dockerlab.yml"
    if not cfg_path.is_file():
        return ""
    try:
        text = cfg_path.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r"(?m)^\s*type:\s*(nginx|apache|none)\s*$", text)
        if m:
            return m.group(1)
        m2 = re.search(r"(?m)^webserver:\s*(nginx|apache|none)\s*$", text)
        if m2:
            return m2.group(1)
    except Exception:
        pass
    return ""


def _load_php_versions() -> list[str]:
    """Read supported PHP versions strictly from local versions.json (zero Docker calls)."""
    if not _PHP_VER_MANIFEST.is_file():
        return []
    try:
        data = json.loads(_PHP_VER_MANIFEST.read_text(encoding="utf-8"))
        vers = data.get("versions") or {}
        if isinstance(vers, dict):
            return sorted(str(k) for k in vers.keys())
    except Exception:
        pass
    return []


def _load_php_extensions() -> list[str]:
    if not _PHP_EXT_MANIFEST.is_file():
        return []
    try:
        data = json.loads(_PHP_EXT_MANIFEST.read_text(encoding="utf-8"))
        exts = data.get("extensions") or {}
        if isinstance(exts, dict):
            return sorted(str(k) for k in exts.keys())
    except Exception:
        pass
    return []


def _parse_compose_services(compose_path: Path) -> list[str]:
    """Lightweight top-level `services:` extractor avoiding PyYAML import on Tab presses."""
    if not compose_path.is_file():
        return []
    services: list[str] = []
    in_services = False
    svc_indent: int | None = None
    try:
        for raw in compose_path.read_text(encoding="utf-8").splitlines():
            stripped = raw.strip()
            if not stripped or stripped.startswith("#"):
                continue
            indent = len(raw) - len(raw.lstrip(" "))
            if indent == 0:
                in_services = (stripped == "services:" or stripped.startswith("services:"))
                svc_indent = None
                continue
            if in_services:
                m = re.match(r"^([a-zA-Z0-9_-]+):\s*(?:#.*)?$", stripped)
                if m:
                    if svc_indent is None:
                        svc_indent = indent
                    if indent == svc_indent:
                        services.append(m.group(1))
    except Exception:
        return []
    return services


def _project_services(entry: dict[str, Any], adapter: dict[str, Any] | None) -> list[str]:
    proj_path = Path(str(entry.get("path") or ""))
    svcs = _parse_compose_services(proj_path / "compose.yml")
    if svcs:
        return sorted(set(svcs))
    fallback: list[str] = []
    if adapter:
        rt_svc = str(((adapter.get("default_runtime") or {}).get("service")) or "")
        if rt_svc:
            fallback.append(rt_svc)
        for ws in adapter.get("allowed_webservers") or []:
            if ws and ws != "none":
                fallback.append(str(ws))
    return sorted(set(fallback))


def _top_level_commands() -> list[str]:
    from .help_docs import ROOT_COMMAND_GROUPS
    cmds: list[str] = []
    for _, items in ROOT_COMMAND_GROUPS:
        for name, _ in items:
            cmds.append(name)
    if "clean" not in cmds:
        cmds.append("clean")
    return sorted(set(cmds))


def _generic_guide_topics() -> list[str]:
    from .help_docs import GENERIC_GUIDES
    return list(GENERIC_GUIDES.keys())


FLAG_ALIASES: dict[str, str] = {
    "--db": "--database",
    "--database": "--db",
}


def _used_flags(tokens: list[str]) -> set[str]:
    used: set[str] = set()
    for t in tokens:
        if t.startswith("--"):
            key = t.split("=", 1)[0]
            used.add(key)
            if key in FLAG_ALIASES:
                used.add(FLAG_ALIASES[key])
        elif t.startswith("-") and len(t) == 2:
            used.add(t)
    return used


def _filter_flags(flags: list[str], used: set[str]) -> list[str]:
    return [f for f in flags if f in REPEATABLE_FLAGS or f not in used]


def _filter_prefix(items: list[str], cur: str) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item not in seen and item.startswith(cur):
            seen.add(item)
            out.append(item)
    return out


def _flag_values(cmd: str, flag: str, pos_args: list[str], adapters: dict[str, dict[str, Any]]) -> list[str] | None:
    if cmd == "create" and pos_args:
        adapter = adapters.get(pos_args[0])
        if not adapter:
            return []
        if flag in ("--db", "--database"):
            default_db = str(adapter.get("default_database") or "mariadb")
            return sorted(str(x) for x in (adapter.get("allowed_databases") or [default_db]))
        if flag == "--web":
            return sorted(str(x) for x in (adapter.get("allowed_webservers") or ["none"]))
        if flag == "--runtime-version":
            vers = ((adapter.get("default_runtime") or {}).get("supported_versions")) or []
            return [str(v) for v in vers]
        if flag == "--mode":
            return [str(m) for m in (adapter.get("modes") or ["fresh", "empty"])]
        if flag == "--web-tag":
            # Determine selected --web or adapter default_webserver
            ws = str(adapter.get("default_webserver") or "none")
            return _load_cached_tags(ws) if ws in ("nginx", "apache") else []
    if cmd == "list":
        if flag == "--state":
            return list(_LIST_STATES)
        if flag == "--stack":
            return sorted(adapters.keys())
    return None


def complete(words: list[str], cword: int) -> list[str]:
    """Compute completion candidates for `words` at index `cword` (never raises, never runs Docker)."""
    if not words:
        return _top_level_commands() + GLOBAL_FLAGS
    if cword < 0:
        cword = 0
    if cword >= len(words):
        words = [*words, ""]
    cur = words[cword]
    prev_tokens = words[1:cword]

    # Strip leading global flags before locating command
    cmd_idx = 0
    while cmd_idx < len(prev_tokens) and prev_tokens[cmd_idx] in ("--no-color",):
        cmd_idx += 1

    # Completing the command itself (position 1)
    if cmd_idx >= len(prev_tokens):
        candidates = _top_level_commands() + GLOBAL_FLAGS
        return _filter_prefix(candidates, cur)

    cmd = prev_tokens[cmd_idx]
    rest = prev_tokens[cmd_idx + 1:]
    prev = rest[-1] if rest else cmd
    used = _used_flags(rest)

    # Handle --flag=partial inline value completion
    if cur.startswith("--") and "=" in cur:
        fkey, fval = cur.split("=", 1)
        adapters = _load_adapters()
        pos_only = [t for t in rest if not t.startswith("-")]
        vals = _flag_values(cmd, fkey, pos_only, adapters)
        if vals is not None:
            return [f"{fkey}={v}" for v in _filter_prefix(vals, fval)]
        return []

    # Value expected right after a flag
    if prev.startswith("-"):
        adapters = _load_adapters()
        if cmd == "upgrade" and prev == "--tag":
            pos_only = [t for t in rest[:-1] if not t.startswith("-")]
            if pos_only:
                ent = _load_projects().get(pos_only[0])
                ws = _project_webserver(ent) if ent else ""
                if ws in ("nginx", "apache"):
                    return _filter_prefix(_load_cached_tags(ws), cur)
            return []
        if cmd == "upgrade" and prev == "--version":
            return _filter_prefix(_load_php_versions(), cur)
        if cmd == "create" and prev == "--db-version":
            db_eng = ""
            for idx, tok in enumerate(rest[:-1]):
                if tok in ("--db", "--database") and idx + 1 < len(rest) - 1:
                    db_eng = rest[idx + 1]
                elif tok.startswith("--db="):
                    db_eng = tok.split("=", 1)[1]
                elif tok.startswith("--database="):
                    db_eng = tok.split("=", 1)[1]
            if not db_eng:
                pos_only = [t for t in rest[:-1] if not t.startswith("-")]
                if pos_only and pos_only[0] in adapters:
                    db_eng = str(adapters[pos_only[0]].get("default_database") or "")
            return _filter_prefix(_load_cached_tags(db_eng), cur) if db_eng in ("mariadb", "postgres") else []
        if cmd == "web" and rest and rest[0] == "switch" and prev == "--tag":
            pos_only = [t for t in rest[1:-1] if not t.startswith("-")]
            if len(pos_only) >= 2 and pos_only[1] in ("nginx", "apache"):
                return _filter_prefix(_load_cached_tags(pos_only[1]), cur)
            return []
        if cmd == "create" and prev == "--web-tag":
            ws = ""
            for idx, tok in enumerate(rest[:-1]):
                if tok == "--web" and idx + 1 < len(rest) - 1:
                    ws = rest[idx + 1]
                elif tok.startswith("--web="):
                    ws = tok.split("=", 1)[1]
            if not ws:
                pos_only = [t for t in rest[:-1] if not t.startswith("-")]
                if pos_only and pos_only[0] in adapters:
                    ws = str(adapters[pos_only[0]].get("default_webserver") or "")
            return _filter_prefix(_load_cached_tags(ws), cur) if ws in ("nginx", "apache") else []
        pos_only = [t for t in rest[:-1] if not t.startswith("-")]
        vals = _flag_values(cmd, prev, pos_only, adapters)
        if vals is not None:
            return _filter_prefix(vals, cur)

    # Subcommand groups: infra, php, completion
    if cmd in SUBCOMMANDS:
        if not rest:
            if cur.startswith("-"):
                return _filter_prefix(_filter_flags(COMMAND_FLAGS.get(cmd, []), used), cur)
            return _filter_prefix(sorted(SUBCOMMANDS[cmd]), cur)
        subcmd = rest[0]
        sub_rest = rest[1:]
        sub_pos = [t for t in sub_rest if not t.startswith("-")]
        sub_key = f"{cmd} {subcmd}"
        if cur.startswith("-"):
            return _filter_prefix(_filter_flags(COMMAND_FLAGS.get(sub_key, ["-h", "--help"]), _used_flags(sub_rest)), cur)
        if cmd == "php" and subcmd in ("enable", "disable"):
            if len(sub_pos) == 0:
                return _filter_prefix(_load_php_extensions(), cur)
            if len(sub_pos) == 1:
                adapters = _load_adapters()
                projects = _load_projects()
                return _filter_prefix(_ordered_project_names(projects, runtime_filter="php", adapters=adapters), cur)
            return []
        if cmd == "php" and subcmd == "check":
            if len(sub_pos) == 0:
                adapters = _load_adapters()
                projects = _load_projects()
                return _filter_prefix(_ordered_project_names(projects, runtime_filter="php", adapters=adapters), cur)
            return []
        if cmd == "snapshot":
            projects = _load_projects()
            if subcmd in ("create", "list"):
                if len(sub_pos) == 0:
                    return _filter_prefix(_ordered_project_names(projects), cur)
                return _filter_prefix(_filter_flags(COMMAND_FLAGS.get(sub_key, []), _used_flags(sub_rest)), cur)
            if subcmd in ("restore", "delete"):
                if len(sub_pos) == 0:
                    return _filter_prefix(_ordered_project_names(projects), cur)
                if len(sub_pos) == 1:
                    ent = projects.get(sub_pos[0])
                    if ent:
                        return _filter_prefix(_load_snapshot_ids(ent), cur)
                return _filter_prefix(_filter_flags(COMMAND_FLAGS.get(sub_key, []), _used_flags(sub_rest)), cur)
        if cmd == "images" and subcmd == "tags":
            if len(sub_pos) == 0:
                return _filter_prefix(_load_policy_services(), cur)
            return _filter_prefix(_filter_flags(COMMAND_FLAGS.get(sub_key, []), _used_flags(sub_rest)), cur)
        if cmd == "web" and subcmd == "switch":
            projects = _load_projects()
            if len(sub_pos) == 0:
                return _filter_prefix(_ordered_project_names(projects), cur)
            if len(sub_pos) == 1:
                ent = projects.get(sub_pos[0])
                adp = _load_adapters().get(str(ent.get("stack") or "")) if ent else None
                ws_list = [w for w in ((adp or {}).get("allowed_webservers") or ["nginx", "apache"]) if w != "none"]
                return _filter_prefix(sorted(ws_list), cur)
            return _filter_prefix(_filter_flags(COMMAND_FLAGS.get(sub_key, []), _used_flags(sub_rest)), cur)
        if cmd == "service":
            projects = _load_projects()
            if subcmd == "list":
                if len(sub_pos) == 0:
                    return _filter_prefix(_ordered_project_names(projects), cur)
                return _filter_prefix(_filter_flags(COMMAND_FLAGS.get(sub_key, []), _used_flags(sub_rest)), cur)
            if subcmd in ("add", "remove"):
                if len(sub_pos) == 0:
                    return _filter_prefix(_MANAGED_SERVICES, cur)
                if len(sub_pos) == 1:
                    return _filter_prefix(_ordered_project_names(projects), cur)
                return _filter_prefix(_filter_flags(COMMAND_FLAGS.get(sub_key, []), _used_flags(sub_rest)), cur)
        return _filter_prefix(_filter_flags(COMMAND_FLAGS.get(sub_key, []), _used_flags(sub_rest)), cur)

    # help [command] [subcommand]
    if cmd == "help":
        pos = [t for t in rest if not t.startswith("-")]
        if len(pos) == 0:
            return _filter_prefix(_top_level_commands(), cur)
        if len(pos) == 1 and pos[0] in SUBCOMMANDS:
            return _filter_prefix(sorted(SUBCOMMANDS[pos[0]]), cur)
        return []

    # guide [topic]
    if cmd == "guide":
        if cur.startswith("-"):
            return _filter_prefix(_filter_flags(COMMAND_FLAGS["guide"], used), cur)
        adapters = _load_adapters()
        topics = _generic_guide_topics() + sorted(adapters.keys())
        pos = [t for t in rest if not t.startswith("-")]
        if not pos:
            return _filter_prefix(topics + _filter_flags(["--list", "--all", "--pager"], used), cur)
        return _filter_prefix(_filter_flags(COMMAND_FLAGS["guide"], used), cur)

    # upgrade <project> <web|php> [--tag <tag> | --version <8.x> [--force]]
    if cmd == "upgrade":
        if cur.startswith("-"):
            return _filter_prefix(_filter_flags(COMMAND_FLAGS["upgrade"], used), cur)
        pos: list[str] = []
        skip_next = False
        for t in rest:
            if skip_next:
                skip_next = False
                continue
            if t in ("--tag", "--version"):
                skip_next = True
                continue
            if not t.startswith("-"):
                pos.append(t)
        if len(pos) == 0:
            return _filter_prefix(_ordered_project_names(_load_projects()), cur)
        if len(pos) == 1:
            return _filter_prefix(["php", "web"], cur)
        return _filter_prefix(_filter_flags(COMMAND_FLAGS["upgrade"], used), cur)

    # adopt <source> [flags...]
    if cmd == "adopt":
        adapters = _load_adapters()
        # Resolve --stack if already provided on the command line
        sel_stack = ""
        for idx, tok in enumerate(rest[:-1]):
            if tok == "--stack" and idx + 1 < len(rest) - 1:
                sel_stack = rest[idx + 1]
            elif tok.startswith("--stack="):
                sel_stack = tok.split("=", 1)[1]
        sel_adp = adapters.get(sel_stack) if sel_stack else None

        if prev == "--stack":
            return _filter_prefix(sorted(adapters.keys()), cur)
        if prev in ("--db", "--database"):
            if sel_adp:
                def_db = str(sel_adp.get("default_database") or "mariadb")
                return _filter_prefix(sorted(str(x) for x in (sel_adp.get("allowed_databases") or [def_db])), cur)
            return _filter_prefix(["mariadb", "none", "postgres"], cur)
        if prev == "--web":
            if sel_adp:
                return _filter_prefix(sorted(str(x) for x in (sel_adp.get("allowed_webservers") or ["none"])), cur)
            return _filter_prefix(["apache", "nginx", "none"], cur)
        if prev == "--profile":
            return _filter_prefix(["queue", "scheduler", "vite", "worker"], cur)
        if prev == "--runtime-version":
            if sel_adp:
                vers = ((sel_adp.get("default_runtime") or {}).get("supported_versions")) or []
                return _filter_prefix([str(v) for v in vers], cur)
            return _filter_prefix(_load_php_versions(), cur)
        if prev in ("--web-tag", "--db-version"):
            target_key = ("nginx" if prev == "--web-tag" else "mariadb")
            if sel_adp and prev == "--web-tag":
                dw = str(sel_adp.get("default_webserver") or "")
                if dw in ("nginx", "apache"):
                    target_key = dw
            elif sel_adp and prev == "--db-version":
                dd = str(sel_adp.get("default_database") or "")
                if dd in ("mariadb", "postgres"):
                    target_key = dd
            for idx, tok in enumerate(rest[:-1]):
                if prev == "--web-tag" and tok == "--web" and idx + 1 < len(rest) - 1:
                    target_key = rest[idx + 1]
                elif prev == "--db-version" and tok in ("--db", "--database") and idx + 1 < len(rest) - 1:
                    target_key = rest[idx + 1]
            return _filter_prefix(_load_cached_tags(target_key), cur) if target_key in ("nginx", "apache", "mariadb", "postgres") else []
        if prev in ("--spec", "--import-db", "--dir"):
            return []
        if cur.startswith("-") or len([t for t in rest if not t.startswith("-")]) >= 1:
            return _filter_prefix(_filter_flags(COMMAND_FLAGS["adopt"], used), cur)
        return []

    # create <stack> <name> [flags...]
    if cmd == "create":
        adapters = _load_adapters()
        pos = [t for t in rest if not t.startswith("-")]
        # Careful: tokens that are values of value-taking flags shouldn't count as positional args
        value_flags = {"--port", "--extra-port", "--dir", "--runtime-version", "--app-version", "--web", "--web-tag", "--db", "--database", "--db-version", "--mode"}
        clean_pos: list[str] = []
        skip_next = False
        for t in rest:
            if skip_next:
                skip_next = False
                continue
            if t in value_flags:
                skip_next = True
                continue
            if not t.startswith("-"):
                clean_pos.append(t)
        if len(clean_pos) == 0 and not cur.startswith("-"):
            return _filter_prefix(sorted(adapters.keys()), cur)
        if len(clean_pos) >= 2 or cur.startswith("-"):
            flags = list(COMMAND_FLAGS["create"])
            if clean_pos and not (adapters.get(clean_pos[0]) or {}).get("supports_app_version"):
                flags = [f for f in flags if f != "--app-version"]
            return _filter_prefix(_filter_flags(flags, used), cur)
        return []

    # Project-scoped commands
    if cmd in PROJECT_COMMANDS:
        if cur.startswith("-"):
            return _filter_prefix(_filter_flags(COMMAND_FLAGS.get(cmd, ["-h", "--help"]), used), cur)
        pos: list[str] = []
        value_flags = {"--tail", "--restore-db", "--confirm"}
        skip_next = False
        for t in rest:
            if skip_next:
                skip_next = False
                continue
            if t in value_flags:
                skip_next = True
                continue
            if not t.startswith("-"):
                pos.append(t)
        projects = _load_projects()
        if len(pos) == 0:
            return _filter_prefix(_ordered_project_names(projects, cmd=cmd), cur)
        pname = pos[0]
        entry = projects.get(pname)
        if len(pos) == 1 and entry:
            adapters = _load_adapters()
            adapter = adapters.get(str(entry.get("stack") or ""))
            if cmd == "run" and adapter:
                hooks = sorted((adapter.get("hooks") or {}).keys())
                return _filter_prefix(hooks, cur)
            if cmd in ("logs", "exec"):
                return _filter_prefix(_project_services(entry, adapter), cur)
        return _filter_prefix(_filter_flags(COMMAND_FLAGS.get(cmd, ["-h", "--help"]), used), cur)

    # list, stacks, cleanup/clean, register
    if cur.startswith("-") or cmd in ("list", "stacks", "cleanup", "clean"):
        return _filter_prefix(_filter_flags(COMMAND_FLAGS.get(cmd, ["-h", "--help"]), used), cur)
    return []


def main_complete(argv: list[str]) -> int:
    """Entry point for hidden `dev __complete <cword> <words...>`."""
    try:
        if not argv:
            return 0
        cword = int(argv[0])
        words = argv[1:]
        for item in complete(words, cword):
            print(item)
    except Exception:
        return 0
    return 0


def render_bash_completion() -> str:
    return r"""# Bash tab completion for DockerLab `dev` CLI (generated by `dev completion bash`).
_dev_complete() {
    local IFS=$'\n'
    local cur cword
    local -a words=()
    if declare -F _get_comp_words_by_ref >/dev/null 2>&1; then
        _get_comp_words_by_ref -n = cur words cword
    else
        cur="${COMP_WORDS[COMP_CWORD]}"
        cword="${COMP_CWORD}"
        words=("${COMP_WORDS[@]}")
    fi
    local -a results=()
    local line
    while IFS= read -r line; do
        [[ -n "${line}" ]] && results+=("${line}")
    done < <(dev __complete "${cword}" "${words[@]}" 2>/dev/null)
    if [[ ${#results[@]} -eq 0 && "${words[1]:-}" == "adopt" ]]; then
        local prev="${words[cword-1]:-}"
        if [[ "${prev}" == "--dir" ]]; then
            mapfile -t results < <(compgen -d -- "${cur}")
        elif [[ "${prev}" == "--spec" || "${prev}" == "--import-db" || "${cword}" -eq 2 ]]; then
            mapfile -t results < <(compgen -f -- "${cur}")
        fi
    fi
    COMPREPLY=("${results[@]}")
    return 0
}
complete -F _dev_complete dev
"""


def render_zsh_completion() -> str:
    return r"""#compdef dev
# Zsh tab completion for DockerLab `dev` CLI (generated by `dev completion zsh`).
_dev_complete() {
    local -a results
    local cword=$((CURRENT - 1))
    results=("${(@f)$(dev __complete "${cword}" "${words[@]}" 2>/dev/null)}")
    if (( ${#results[@]} > 0 )) && [[ -n "${results[1]}" ]]; then
        compadd -a results
    elif [[ "${words[2]:-}" == "adopt" ]]; then
        local prev="${words[CURRENT-1]:-}"
        if [[ "${prev}" == "--dir" ]]; then
            _files -/
        elif [[ "${prev}" == "--spec" || "${prev}" == "--import-db" || "${CURRENT}" -eq 3 ]]; then
            _files
        fi
    fi
}
compdef _dev_complete dev
"""
