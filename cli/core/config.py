"""Paths, safe .env handling, Compose-safe secrets, and YAML config loader."""

from __future__ import annotations

import os
import re
import secrets
import string
from pathlib import Path
from typing import Any

import yaml

DOCKERLAB_ROOT = Path(os.environ.get("DOCKERLAB_ROOT", str(Path(__file__).resolve().parents[2]))).expanduser()
INFRA_DIR = DOCKERLAB_ROOT / "infrastructure"
INFRA_COMPOSE = INFRA_DIR / "compose.yml"
INFRA_ENV = INFRA_DIR / ".env"
INFRA_SERVICES_JSON = INFRA_DIR / "services.json"
CREATE_DB_SCRIPT = INFRA_DIR / "database" / "scripts" / "create-project-db.sh"
CREATE_PG_DB_SCRIPT = INFRA_DIR / "database" / "scripts" / "create-project-pg-db.sh"
DEFAULT_TEMPLATES_DIR = DOCKERLAB_ROOT / "templates"
REGISTRY_PATH = Path(os.environ.get("DOCKERLAB_REGISTRY", str(Path.home() / ".dockerlab" / "projects.json"))).expanduser()

# Centralized resource naming prefixes (keep legacy prefixes for backward compatibility).
PROJECT_PREFIX = "dlab-"
EDGE_NETWORK_PREFIX = "dlab-edge-"
VOLUME_PREFIX = "dlab_"
LEGACY_PROJECT_PREFIXES: tuple[str, ...] = ("dlb-", "dl-")
LEGACY_EDGE_NETWORK_PREFIXES: tuple[str, ...] = ("dlb-edge-", "dl-edge-")
LEGACY_VOLUME_PREFIXES: tuple[str, ...] = ("dlb_", "dl_")
ALL_PROJECT_PREFIXES: tuple[str, ...] = (PROJECT_PREFIX, *LEGACY_PROJECT_PREFIXES)
ALL_EDGE_NETWORK_PREFIXES: tuple[str, ...] = (EDGE_NETWORK_PREFIX, *LEGACY_EDGE_NETWORK_PREFIXES)
ALL_VOLUME_PREFIXES: tuple[str, ...] = (VOLUME_PREFIX, *LEGACY_VOLUME_PREFIXES)


def default_compose_project_name(project_name: str) -> str:
    if project_name.startswith(ALL_PROJECT_PREFIXES):
        return project_name
    return f"{PROJECT_PREFIX}{project_name}"


def resolve_edge_network_name(project_path: Path, project_name: str, env: dict[str, str] | None = None) -> str:
    """Resolve the active edge network name, honoring legacy `dl-edge-` projects via compose.yml/.env."""
    env_map = env if env is not None else read_env_file(project_path / ".env")
    cfg_path = project_path / "compose.yml"
    if cfg_path.is_file():
        txt = cfg_path.read_text(encoding="utf-8", errors="ignore")
        if f"{EDGE_NETWORK_PREFIX}${{PROJECT_NAME" in txt or f"{EDGE_NETWORK_PREFIX}{project_name}" in txt:
            return f"{EDGE_NETWORK_PREFIX}{project_name}"
        for lp in LEGACY_EDGE_NETWORK_PREFIXES:
            if f"{lp}${{PROJECT_NAME" in txt or f"{lp}{project_name}" in txt:
                return f"{lp}{project_name}"
    compose_proj = (env_map.get("COMPOSE_PROJECT_NAME") or "").strip()
    if compose_proj.startswith(LEGACY_PROJECT_PREFIXES):
        return f"{LEGACY_EDGE_NETWORK_PREFIXES[0]}{project_name}"
    return f"{EDGE_NETWORK_PREFIX}{project_name}"

# Strictly exclude '#', '$', quotes, whitespace, and backslash so Docker Compose .env never mangles values.
SAFE_SECRET_ALPHABET = string.ascii_letters + string.digits + "-_=+"
FORBIDDEN_SECRET_CHARS = set("#$'\"\\ \t\r\n")

VALID_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,47}$")
VALID_SQL_ID_RE = re.compile(r"^[a-zA-Z0-9_]{1,64}$")
VALID_SQL_USER_RE = re.compile(r"^[a-zA-Z0-9_]{1,32}$")


def get_templates_dir() -> Path:
    override = os.environ.get("DOCKERLAB_TEMPLATES_DIR")
    return Path(override).expanduser() if override else DEFAULT_TEMPLATES_DIR


def validate_project_name(name: str) -> None:
    if not VALID_SLUG_RE.match(name):
        raise ValueError(
            f"Invalid project name '{name}'. Use lowercase letters, digits, and hyphens (start with alphanumeric, max 48)."
        )


def validate_sql_identifier(value: str, kind: str = "database") -> None:
    pat = VALID_SQL_USER_RE if kind == "user" else VALID_SQL_ID_RE
    if not pat.match(value):
        raise ValueError(f"Invalid SQL {kind} identifier '{value}'.")


def generate_secret(length: int = 48) -> str:
    if length < 12:
        raise ValueError("Secret length must be >= 12.")
    return "".join(secrets.choice(SAFE_SECRET_ALPHABET) for _ in range(length))


def sanitize_sql_name(project_name: str, suffix: str) -> str:
    base = re.sub(r"[^a-zA-Z0-9_]", "_", project_name).strip("_")
    max_base = 24 if suffix == "_user" else 56
    return f"{base[:max_base]}{suffix}"


def read_env_file(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    if not path.is_file():
        return data
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        data[key.strip()] = val.strip()
    return data


def read_env_template_order(path: Path) -> list[str]:
    lines: list[str] = []
    if path.is_file():
        lines = path.read_text(encoding="utf-8").splitlines()
    return lines


def write_env_file_atomic(path: Path, values: dict[str, str], template_path: Path | None = None) -> None:
    """Write .env atomically with mode 0600, preserving template comments/order when available."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rendered: list[str] = []
    written_keys: set[str] = set()

    if template_path and template_path.is_file():
        for raw in read_env_template_order(template_path):
            stripped = raw.strip()
            if stripped and not stripped.startswith("#") and "=" in stripped:
                key = stripped.split("=", 1)[0].strip()
                if key in values:
                    rendered.append(f"{key}={values[key]}")
                    written_keys.add(key)
                    continue
            rendered.append(raw)

    extras = [k for k in values if k not in written_keys]
    if extras:
        if rendered and rendered[-1] != "":
            rendered.append("")
        for k in extras:
            rendered.append(f"{k}={values[k]}")

    tmp = path.with_suffix(".env.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(rendered) + "\n")
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def load_yaml(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"YAML file not found: {path}")
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ValueError(f"Expected mapping in YAML file: {path}")
    return raw


def save_yaml_atomic(path: Path, data: dict[str, Any]) -> None:
    tmp = path.with_suffix(".yml.tmp")
    text = yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def port_required_for_profiles(pdef: dict[str, Any], active_profiles: set[str]) -> bool:
    """Return True when a port definition should be allocated for the active profile set."""
    if pdef.get("primary"):
        return True
    req_prof = str(pdef.get("profile") or "").strip().lower()
    if not req_prof:
        return True
    return req_prof in active_profiles


def resolve_source_dir(proj_path: Path, cfg_or_norm: dict[str, Any] | None = None) -> Path:
    """Resolve a project's source directory (backward-compatible default: `<proj_path>/src`)."""
    raw = ""
    if isinstance(cfg_or_norm, dict):
        raw = str(cfg_or_norm.get("source_dir") or "").strip()
    if not raw:
        env = read_env_file(proj_path / ".env")
        raw = (env.get("SOURCE_DIR") or "").strip()
    if not raw or raw in (".src", "./src", "src"):
        return (proj_path / "src").resolve()
    p = Path(raw).expanduser()
    return p.resolve() if p.is_absolute() else (proj_path / p).resolve()


def normalize_project_config(cfg: dict[str, Any], adapter: dict[str, Any]) -> dict[str, Any]:
    """Normalize both legacy v1 schema (project/php/webserver) and multi-stack schema (runtimes/ports)."""
    proj = cfg.get("project") if isinstance(cfg.get("project"), dict) else {}
    name = cfg.get("name") or proj.get("name")
    stack = cfg.get("stack") or proj.get("type") or adapter.get("stack")
    domain = cfg.get("domain") or proj.get("domain") or f"{name}.local"

    # Runtime extraction (generic across php, python, node, custom)
    default_rt = adapter.get("default_runtime") or {}
    rt_name = default_rt.get("name")
    runtimes = cfg.get("runtimes") if isinstance(cfg.get("runtimes"), dict) else {}
    rt_cfg: dict[str, Any] = {}
    if rt_name and isinstance(runtimes.get(rt_name), dict):
        rt_cfg = dict(runtimes[rt_name])
    elif rt_name and isinstance(cfg.get(rt_name), dict):
        rt_cfg = dict(cfg[rt_name])

    # Webserver
    ws_raw = cfg.get("webserver")
    ws_tag = ""
    if isinstance(ws_raw, dict):
        ws_type = ws_raw.get("type", adapter.get("default_webserver", "none"))
        ws_tag = str(ws_raw.get("tag") or "").strip()
    elif isinstance(ws_raw, str):
        ws_type = ws_raw
    else:
        ws_type = adapter.get("default_webserver", "none")

    # Services normalization
    svcs_raw = cfg.get("services") if isinstance(cfg.get("services"), dict) else {}
    services: dict[str, dict[str, Any]] = {}
    for sname, smeta in svcs_raw.items():
        if isinstance(smeta, dict):
            key = "mariadb" if sname == "database" else sname
            services[key] = dict(smeta)

    # Database engine resolution (backward-compatible with earlier v1 dockerlab.yml schemas)
    db_cfg = cfg.get("database") if isinstance(cfg.get("database"), dict) else {}
    raw_engine = str(db_cfg.get("engine") or "").strip().lower()
    if raw_engine in {"mariadb", "postgres", "none"}:
        db_engine = raw_engine
    elif services.get("postgres", {}).get("enabled") is True:
        db_engine = "postgres"
    elif services.get("mariadb", {}).get("enabled") is True:
        db_engine = "mariadb"
    elif services.get("mariadb", {}).get("enabled") is False and services.get("postgres", {}).get("enabled") is False:
        db_engine = "none"
    elif services.get("mariadb", {}).get("enabled") is False and "postgres" not in services:
        db_engine = "none"
    else:
        db_engine = str(adapter.get("default_database") or "").strip().lower()
        if not db_engine:
            db_engine = "mariadb" if (adapter.get("services") or {}).get("mariadb", {}).get("enabled_default", False) else "none"

    # Database mode & version (backward compatible: absent mode ALWAYS means 'shared')
    raw_mode = str(db_cfg.get("mode") or "").strip().lower()
    if db_engine == "none":
        db_mode = "none"
        db_version = ""
    else:
        db_mode = raw_mode if raw_mode in {"shared", "local"} else "shared"
        db_version = str(db_cfg.get("version") or "").strip()

    # Optional extra Compose profiles (stack-agnostic: e.g. vite, queue, scheduler, worker)
    raw_profiles = cfg.get("profiles")
    extra_profiles = [str(p).strip() for p in raw_profiles if str(p).strip()] if isinstance(raw_profiles, list) else []

    # Optional custom source directory (empty string means default ./src for full v1/v2 compatibility)
    source_dir = str(cfg.get("source_dir") or "").strip()

    return {
        "name": name,
        "stack": stack,
        "domain": domain,
        "source_dir": source_dir,
        "runtime_name": rt_name,
        "runtime_version": str(rt_cfg.get("version") or default_rt.get("version") or ""),
        "runtime_extensions": list(rt_cfg.get("extensions") or []),
        "xdebug": bool(rt_cfg.get("xdebug", False)),
        "webserver": str(ws_type),
        "webserver_tag": ws_tag,
        "profiles": extra_profiles,
        "db_engine": db_engine,
        "db_mode": db_mode,
        "db_version": db_version,
        "services": services,
        "ports": cfg.get("ports") if isinstance(cfg.get("ports"), dict) else {},
    }
