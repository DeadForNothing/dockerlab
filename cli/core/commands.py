"""All MVP v1 commands for DockerLab multi-stack `dev` CLI (zero stack-specific branches)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Any

from .adapters import discover_adapters, get_adapter, run_adapter_hook
from .config import (
    DOCKERLAB_ROOT,
    INFRA_ENV,
    default_compose_project_name,
    generate_secret,
    load_yaml,
    normalize_project_config,
    port_required_for_profiles,
    read_env_file,
    resolve_edge_network_name,
    resolve_source_dir,
    sanitize_sql_name,
    save_yaml_atomic,
    validate_project_name,
    write_env_file_atomic,
)
from .docker_ops import (
    check_runtime_extensions,
    create_project_db,
    create_project_pg_db,
    dump_database_gz,
    ensure_infra_for_project,
    ensure_infra_up,
    ensure_redis_up,
    ensure_shared_cache_volumes,
    find_local_db_container,
    infra_down_safe,
    infra_status,
    inspect_compose_containers,
    is_legacy_baked_web_project,
    list_active_services_for_profile,
    list_cleanup_candidates,
    list_php_compose_services,
    list_project_containers_by_label,
    list_tagged_local_images,
    local_db_status,
    project_compose_cmd,
    project_compose_cmd_all_profiles,
    remove_local_db_volume_safe,
    restore_database_gz,
    run_cmd,
    run_web_config_test,
    verify_project_torn_down,
    wait_for_http,
    wait_for_local_db_healthy,
)
from .image_policy import (
    collect_image_references,
    db_volume_mount_path,
    default_image_for,
    fetch_service_tags,
    local_db_volume_name,
    protected_base_images,
    shared_db_default_tag,
    validate_tag,
)
from .php_compat import check_composer_compatibility
from .registry import (
    allocate_free_port,
    check_port_available,
    get_project,
    load_registry,
    remove_project,
    upsert_project,
    utc_now,
)


def _require_registered(name: str) -> tuple[dict[str, Any], Path, dict[str, Any], dict[str, Any]]:
    entry = get_project(name)
    if not entry:
        raise ValueError(f"Project '{name}' is not registered. Use `dev list` or `dev register <path>`.")
    proj_path = Path(entry["path"])
    if not proj_path.is_dir():
        raise FileNotFoundError(f"Project directory missing: {proj_path}")
    adapter = get_adapter(entry["stack"])
    cfg_path = proj_path / adapter.get("config_file", "dockerlab.yml")
    raw_cfg = load_yaml(cfg_path) if cfg_path.is_file() else {}
    norm = normalize_project_config(raw_cfg, adapter)
    return entry, proj_path, adapter, norm


def _default_compose_project_name(project_name: str) -> str:
    return default_compose_project_name(project_name)


def _sync_project_env(
    project_path: Path,
    adapter: dict[str, Any],
    norm: dict[str, Any],
    ports: dict[str, int],
    *,
    db_name: str | None = None,
    db_user: str | None = None,
    db_password: str | None = None,
    extra_overrides: dict[str, str] | None = None,
    skip_app_env_sync: bool = False,
) -> dict[str, str]:
    """Synchronize project .env (mode 0600) from dockerlab.yml + infrastructure/.env while preserving existing secrets."""
    env_path = project_path / ".env"
    tmpl_env = project_path / adapter.get("env_example", ".env.example")
    if not tmpl_env.is_file():
        tmpl_env = Path(adapter["_dir"]) / adapter.get("env_example", ".env.example")

    existing = read_env_file(env_path)
    infra_env = read_env_file(INFRA_ENV)

    values = dict(existing)
    name = norm["name"]
    values["PROJECT_NAME"] = name
    values.setdefault("COMPOSE_PROJECT_NAME", _default_compose_project_name(name))
    values["HOST_UID"] = existing.get("HOST_UID") or str(os.getuid())
    values["HOST_GID"] = existing.get("HOST_GID") or str(os.getgid())
    values["DOCKERLAB_HOME"] = str(DOCKERLAB_ROOT)
    # Optional custom source directory (keep unset for default ./src so existing v1/v2 projects stay untouched)
    src_dir_cfg = (norm.get("source_dir") or "").strip()
    if src_dir_cfg:
        values["SOURCE_DIR"] = src_dir_cfg
    elif "SOURCE_DIR" in existing and existing["SOURCE_DIR"]:
        values["SOURCE_DIR"] = existing["SOURCE_DIR"]
    else:
        values.pop("SOURCE_DIR", None)
    resolved_src_dir = resolve_source_dir(project_path, norm)

    # Official pinned webserver images (used by RO-mounted templates; harmless for legacy/none)
    allowed_ws = adapter.get("allowed_webservers") or ["none"]
    if any(w in allowed_ws for w in ("nginx", "apache")):
        _, def_ng_img = default_image_for("nginx")
        _, def_ap_img = default_image_for("apache")
        ws_cur = norm.get("webserver", "none")
        ws_tag_cur = (norm.get("webserver_tag") or "").strip()
        if ws_cur == "nginx" and ws_tag_cur:
            values["WEB_IMAGE_NGINX"] = validate_tag("nginx", ws_tag_cur)
        else:
            values["WEB_IMAGE_NGINX"] = existing.get("WEB_IMAGE_NGINX") or def_ng_img
        if ws_cur == "apache" and ws_tag_cur:
            values["WEB_IMAGE_APACHE"] = validate_tag("apache", ws_tag_cur)
        else:
            values["WEB_IMAGE_APACHE"] = existing.get("WEB_IMAGE_APACHE") or def_ap_img

    # Runtime version & xdebug
    rt_name = norm.get("runtime_name")
    if rt_name and norm.get("runtime_version"):
        env_key = (adapter.get("default_runtime") or {}).get("version_env_key") or f"{rt_name.upper()}_VERSION"
        values[env_key] = str(norm["runtime_version"])
    if (adapter.get("default_runtime") or {}).get("supports_xdebug"):
        values["XDEBUG_MODE"] = existing.get("XDEBUG_MODE") or ("develop" if norm.get("xdebug") else "off")

    # Webserver + optional extra profiles (comma-separated, deduplicated, stack-agnostic)
    profile_list: list[str] = []
    ws = norm.get("webserver", "none")
    if ws and ws != "none":
        profile_list.append(ws)
    for ep in norm.get("profiles") or []:
        if ep and ep != "none" and ep not in profile_list:
            profile_list.append(ep)
    if profile_list:
        values["COMPOSE_PROFILES"] = ",".join(profile_list)
    elif "COMPOSE_PROFILES" in values:
        values["COMPOSE_PROFILES"] = ""

    # Ports (primary + extras; profile-bound ports allocate only when enabled or already set)
    port_defs = adapter.get("ports") or []
    active_prof_set = {p.strip().lower() for p in profile_list if p.strip()}
    primary_port: int | None = None
    chosen_ports = set(ports.values())
    for pdef in port_defs:
        pname = pdef["name"]
        env_key = pdef["env_key"]
        if pname in ports:
            values[env_key] = str(ports[pname])
        elif existing.get(env_key, "").isdigit():
            ports[pname] = int(existing[env_key])
            chosen_ports.add(ports[pname])
        elif port_required_for_profiles(pdef, active_prof_set):
            new_port = allocate_free_port(int(pdef["default"]), already_chosen=chosen_ports)
            ports[pname] = new_port
            values[env_key] = str(new_port)
            chosen_ports.add(new_port)
            print(f"[OK] Auto-allocated free port {new_port} for enabled profile port '{pname}'.")
        if pdef.get("primary"):
            primary_port = ports.get(pname)
    for pname, pval in ports.items():
        if not any(pd["name"] == pname for pd in port_defs):
            values[f"{pname.upper()}_PORT"] = str(pval)

    # URL env keys derived from primary port
    if primary_port:
        base_url = f"http://127.0.0.1:{primary_port}"
        for ukey in adapter.get("url_env_keys") or []:
            if not values.get(ukey) or values[ukey].startswith("http://127.0.0.1:"):
                values[ukey] = base_url

    # Shared services (generic, engine-aware; infer safely if caller omits db_engine)
    svcs = norm.get("services") or {}
    adapter_svcs = adapter.get("services") or {}
    db_engine = norm.get("db_engine")
    if not db_engine:
        if svcs.get("postgres", {}).get("enabled") is True:
            db_engine = "postgres"
        elif svcs.get("mariadb", {}).get("enabled") is True:
            db_engine = "mariadb"
        elif svcs.get("mariadb", {}).get("enabled") is False:
            db_engine = "none"
        else:
            db_engine = str(adapter.get("default_database") or "none")
    values["DB_ENGINE"] = db_engine
    db_mode = norm.get("db_mode") or ("none" if db_engine == "none" else "shared")
    db_version = (norm.get("db_version") or "").strip()
    if db_engine == "none":
        db_mode = "none"
    values["DB_MODE"] = db_mode
    if db_engine in ("postgres", "mariadb"):
        is_local = db_mode == "local"
        if is_local:
            if not db_version:
                raise ValueError(f"Project '{name}' has database.mode=local but no database.version set.")
            local_img = validate_tag(db_engine, db_version)
            local_vol = existing.get("LOCAL_DB_VOLUME") or local_db_volume_name(name)
            mount_path = db_volume_mount_path(db_engine, db_version)
            overlay_file = DOCKERLAB_ROOT / "infrastructure" / "db-profiles" / f"local-{db_engine}.yml"
            values["COMPOSE_PATH_SEPARATOR"] = ":"
            values["COMPOSE_FILE"] = f"compose.yml:{overlay_file}"
            values["LOCAL_DB_IMAGE"] = local_img
            values["LOCAL_DB_VOLUME"] = local_vol
            values["LOCAL_DB_MOUNT_PATH"] = mount_path
            values["DB_HOST"] = "db"
            values["DB_PORT"] = "5432" if db_engine == "postgres" else "3306"
            if db_engine == "mariadb":
                if not values.get("DB_ROOT_PASSWORD") or "REPLACE_" in values.get("DB_ROOT_PASSWORD", ""):
                    values["DB_ROOT_PASSWORD"] = generate_secret(32)
            else:
                values.pop("DB_ROOT_PASSWORD", None)
        else:
            for lk in ("COMPOSE_FILE", "COMPOSE_PATH_SEPARATOR", "LOCAL_DB_IMAGE", "LOCAL_DB_VOLUME", "LOCAL_DB_MOUNT_PATH", "DB_ROOT_PASSWORD"):
                values.pop(lk, None)
            values["DB_HOST"] = "postgres" if db_engine == "postgres" else "mariadb"
            values["DB_PORT"] = "5432" if db_engine == "postgres" else "3306"

        if db_name:
            values["DB_NAME"] = db_name
        else:
            values.setdefault("DB_NAME", sanitize_sql_name(name, "_db"))
        if db_user:
            values["DB_USER"] = db_user
        else:
            values.setdefault("DB_USER", sanitize_sql_name(name, "_user"))
        if db_password:
            values["DB_PASSWORD"] = db_password
        elif not values.get("DB_PASSWORD") or "REPLACE_" in values.get("DB_PASSWORD", ""):
            values["DB_PASSWORD"] = generate_secret(28)
    else:
        for lk in ("COMPOSE_FILE", "COMPOSE_PATH_SEPARATOR", "LOCAL_DB_IMAGE", "LOCAL_DB_VOLUME", "LOCAL_DB_MOUNT_PATH", "DB_ROOT_PASSWORD"):
            values.pop(lk, None)
        for k in ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD"):
            values[k] = ""

    redis_enabled = svcs.get("redis", {}).get("enabled", adapter_svcs.get("redis", {}).get("enabled_default", False))
    r_meta = adapter_svcs.get("redis") or {}
    prefix_env = r_meta.get("prefix_env")
    db_idx_env = r_meta.get("db_index_env")
    if redis_enabled:
        values["REDIS_HOST"] = values.get("REDIS_HOST") or "redis"
        values["REDIS_PORT"] = values.get("REDIS_PORT") or "6379"
        if infra_env.get("REDIS_PASSWORD"):
            values["REDIS_PASSWORD"] = infra_env["REDIS_PASSWORD"]
        if prefix_env and not values.get(prefix_env):
            values[prefix_env] = f"{name}:"
        if db_idx_env and not values.get(db_idx_env):
            values[db_idx_env] = str(svcs.get("redis", {}).get("db_index", 0))
    else:
        for rk in ("REDIS_HOST", "REDIS_PORT", "REDIS_PASSWORD", "REDIS_DB", "REDIS_DATABASE", "REDIS_PREFIX"):
            if rk in values or rk in (prefix_env, db_idx_env):
                values[rk] = ""
        if prefix_env:
            values[prefix_env] = ""
        if db_idx_env:
            values[db_idx_env] = ""

    # Adapter-declared secrets: generate ONLY if missing/empty/placeholder (preserve existing!)
    for skey in adapter.get("secrets") or []:
        cur = values.get(skey, "")
        if not cur or "REPLACE_" in cur:
            values[skey] = generate_secret(48)

    if extra_overrides:
        values.update(extra_overrides)

    write_env_file_atomic(env_path, values, template_path=tmpl_env if tmpl_env.is_file() else None)
    # Invoke optional stack-specific sync_env hook (e.g., updating src/.env without touching core)
    if not skip_app_env_sync and (adapter.get("hooks") or {}).get("sync_env"):
        run_adapter_hook(
            adapter, "sync_env", project_path,
            extra_env={
                "DL_PROJECT_NAME": name,
                "DL_DB_ENGINE": db_engine,
                "DL_SOURCE_DIR": str(resolved_src_dir),
                "DL_HOST_UID": str(values.get("HOST_UID", os.getuid())),
                "DL_HOST_GID": str(values.get("HOST_GID", os.getgid())),
            },
            check=True,
        )
    return values


def _copy_template(adapter: dict[str, Any], dest: Path) -> None:
    src = Path(adapter["_dir"])
    skip = {"adapter.json", "adapter.sh", "guide.md"}
    dest.mkdir(parents=True, exist_ok=True)
    for item in src.iterdir():
        if item.name in skip:
            continue
        target = dest / item.name
        if item.is_dir():
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)


_PLACEHOLDER_DOMAIN_RE = re.compile(r"^[a-z0-9-]+-app\.local$", re.I)


def _update_yaml_metadata(
    cfg_path: Path,
    name: str,
    stack: str,
    runtime_name: str | None,
    runtime_version: str | None,
    webserver: str | None,
    ports: dict[str, int],
    db_engine: str | None = None,
    db_mode: str | None = None,
    db_version: str | None = None,
    domain: str | None = None,
) -> None:
    data = load_yaml(cfg_path) if cfg_path.is_file() else {"schema_version": 1}
    if isinstance(data.get("project"), dict):
        data["project"]["name"] = name
        data["project"]["type"] = stack
        cur_dom = str(data["project"].get("domain") or "").strip()
        if domain:
            data["project"]["domain"] = domain
        elif not cur_dom or _PLACEHOLDER_DOMAIN_RE.fullmatch(cur_dom):
            data["project"]["domain"] = f"{name}.local"
    else:
        data["name"] = name
        data["stack"] = stack
        cur_dom = str(data.get("domain") or "").strip()
        if domain:
            data["domain"] = domain
        elif not cur_dom or _PLACEHOLDER_DOMAIN_RE.fullmatch(cur_dom):
            data["domain"] = f"{name}.local"
    if runtime_name and runtime_version:
        if isinstance(data.get(runtime_name), dict):
            data[runtime_name]["version"] = str(runtime_version)
        else:
            data.setdefault("runtimes", {})
            if isinstance(data["runtimes"].get(runtime_name), dict):
                data["runtimes"][runtime_name]["version"] = str(runtime_version)
            else:
                data["runtimes"][runtime_name] = {"version": str(runtime_version)}
    if webserver is not None:
        if isinstance(data.get("webserver"), dict):
            data["webserver"]["type"] = webserver
        else:
            data["webserver"] = webserver
    if db_engine is not None:
        eff_mode = "none" if db_engine == "none" else (db_mode or "shared")
        db_blk: dict[str, Any] = {"engine": db_engine, "mode": eff_mode}
        if db_engine != "none" and db_version:
            db_blk["version"] = db_version
        data["database"] = db_blk
        if isinstance(data.get("services"), dict):
            if db_engine == "postgres":
                data["services"]["mariadb"] = {"enabled": False, "mode": "shared"}
                data["services"]["postgres"] = {"enabled": True, "mode": eff_mode}
            elif db_engine == "mariadb":
                data["services"]["mariadb"] = {"enabled": True, "mode": eff_mode}
                if "postgres" in data["services"]:
                    data["services"]["postgres"] = {"enabled": False, "mode": "shared"}
            elif db_engine == "none":
                data["services"]["mariadb"] = {"enabled": False, "mode": "shared"}
                if "postgres" in data["services"]:
                    data["services"]["postgres"] = {"enabled": False, "mode": "shared"}
    if ports and (isinstance(data.get("ports"), dict) or not isinstance(data.get("project"), dict)):
        data["ports"] = dict(ports)
    save_yaml_atomic(cfg_path, data)


def _detect_live_state(entry: dict[str, Any], proj_path: Path) -> str:
    if entry.get("state") == "archived":
        return "archived"
    if not (proj_path / "compose.yml").is_file() or not (proj_path / ".env").is_file():
        return entry.get("state", "configured")
    env = read_env_file(proj_path / ".env")
    profile = env.get("COMPOSE_PROFILES") or None
    rows = inspect_compose_containers(proj_path, profile)
    if not rows:
        return "configured" if entry.get("state") != "archived" else "archived"
    states = {str(r.get("State", "")).lower() for r in rows}
    if "running" in states:
        return "running"
    if states & {"exited", "created", "paused"}:
        return "stopped"
    return entry.get("state", "configured")


# ---------------- Commands ----------------

def cmd_infra(args: Any) -> int:
    action = args.action
    if action == "status":
        st = infra_status()
        for cname, info in st.items():
            print(f"{cname:24s} status={info['status']:10s} health={info['health']}")
        return 0
    if action == "up":
        st = ensure_infra_up(tools=args.tools, postgres=args.postgres)
        for cname, info in st.items():
            print(f"{cname:24s} status={info['status']:10s} health={info['health']}")
        return 0
    if action == "down":
        infra_down_safe()
        print("[OK] Shared infrastructure stopped safely (volumes and dockerlab-services preserved).")
        return 0
    raise ValueError(f"Unknown infra action: {action}")


def cmd_stacks(args: Any) -> int:
    adapters = discover_adapters()
    if not adapters:
        print("No adapters found.")
        return 0
    print(f"{'STACK':16s} {'RUNTIME':14s} {'WEBSERVERS':18s} {'PORTS':22s} DESCRIPTION")
    for stack, meta in adapters.items():
        rt = meta.get("default_runtime") or {}
        rt_s = f"{rt.get('name', 'none')}:{rt.get('version', '-')}"
        ws_s = ",".join(meta.get("allowed_webservers") or ["none"])
        ports_s = ",".join(f"{p['name']}:{p['default']}" for p in (meta.get("ports") or [])) or "-"
        print(f"{stack:16s} {rt_s:14s} {ws_s:18s} {ports_s:22s} {meta.get('description', '')}")
    return 0


def _parse_extra_ports(items: list[str] | None) -> dict[str, int]:
    out: dict[str, int] = {}
    for item in items or []:
        if "=" not in item:
            raise ValueError(f"Invalid --extra-port '{item}'. Expected format: name=port")
        k, v = item.split("=", 1)
        k = k.strip()
        if not k or not v.strip().isdigit():
            raise ValueError(f"Invalid --extra-port '{item}'. Expected format: name=port")
        out[k] = int(v.strip())
    return out


def cmd_create(args: Any) -> int:
    validate_project_name(args.name)
    adapter = get_adapter(args.stack)
    if get_project(args.name):
        raise ValueError(f"Project '{args.name}' already exists in registry.")

    base_dir = Path(adapter.get("projects_dir", f"~/Projects/{args.stack}")).expanduser()
    proj_path = Path(args.dir).expanduser().resolve() if args.dir else (base_dir / args.name)
    if proj_path.exists() and any(proj_path.iterdir()):
        raise ValueError(f"Destination directory already exists and is not empty: {proj_path}")

    # Validate runtime version & webserver against adapter manifest
    default_rt = adapter.get("default_runtime") or {}
    rt_name = default_rt.get("name")
    rt_ver = args.runtime_version or default_rt.get("version")
    supported_vers = default_rt.get("supported_versions") or []
    if rt_ver and supported_vers and rt_ver not in supported_vers:
        raise ValueError(f"Unsupported {rt_name} version '{rt_ver}' for stack '{args.stack}'. Supported: {', '.join(supported_vers)}")

    allowed_ws = adapter.get("allowed_webservers") or ["none"]
    ws = args.web or adapter.get("default_webserver", "none")
    if ws not in allowed_ws:
        raise ValueError(f"Unsupported webserver '{ws}' for stack '{args.stack}'. Allowed: {', '.join(allowed_ws)}")

    web_tag = (getattr(args, "web_tag", None) or "").strip()
    if web_tag:
        if ws == "none":
            raise ValueError(f"Stack '{args.stack}' uses webserver=none; --web-tag is not supported.")
        validate_tag(ws, web_tag)
    elif ws in ("nginx", "apache"):
        web_tag, _ = default_image_for(ws)

    default_db = str(adapter.get("default_database") or "mariadb").lower()
    allowed_dbs = [str(x).lower() for x in (adapter.get("allowed_databases") or [default_db])]
    db_engine = (args.db or default_db).strip().lower()
    if db_engine not in allowed_dbs:
        raise ValueError(f"Unsupported database '{db_engine}' for stack '{args.stack}'. Allowed: {', '.join(allowed_dbs)}")

    db_version_req = (getattr(args, "db_version", None) or "").strip()
    if db_engine == "none":
        if db_version_req:
            raise ValueError("Cannot pass --db-version when --db none is selected.")
        db_mode = "none"
        db_version = ""
    else:
        shared_tag = shared_db_default_tag(db_engine)
        if not db_version_req:
            db_mode = "shared"
            db_version = shared_tag
        else:
            validate_tag(db_engine, db_version_req)
            if db_version_req == shared_tag:
                db_mode = "shared"
                db_version = shared_tag
                print(f"[INFO] --db-version '{db_version_req}' matches shared {db_engine}; using shared mode (no extra container).")
            else:
                db_mode = "local"
                db_version = db_version_req

    modes = adapter.get("modes") or ["empty"]
    mode = args.mode or adapter.get("default_mode", modes[0])
    if mode not in modes:
        raise ValueError(f"Unsupported mode '{mode}' for stack '{args.stack}'. Allowed: {', '.join(modes)}")

    app_version = (getattr(args, "app_version", None) or "").strip()
    if app_version:
        if not adapter.get("supports_app_version"):
            raise ValueError(f"Stack '{args.stack}' does not support --app-version.")
        ver_re = str(adapter.get("app_version_regex") or r"^[0-9]+\.[0-9]+(\.[0-9]+)?$")
        if not re.fullmatch(ver_re, app_version):
            raise ValueError(f"Invalid --app-version '{app_version}' for stack '{args.stack}' (expected pattern: {ver_re}).")

    # Allocate primary + extra ports cleanly (skip profile-bound ports unless requested/enabled)
    ports: dict[str, int] = {}
    chosen: set[int] = set()
    extra_requested = _parse_extra_ports(args.extra_port)
    active_create_profiles: set[str] = set()
    for pdef in adapter.get("ports") or []:
        pname = pdef["name"]
        if pdef.get("primary") and args.port:
            ok, reason = check_port_available(args.port)
            if not ok:
                raise ValueError(f"Requested port {args.port} unavailable: {reason}")
            ports[pname] = args.port
        elif pname in extra_requested:
            ok, reason = check_port_available(extra_requested[pname])
            if not ok:
                raise ValueError(f"Requested port {extra_requested[pname]} unavailable: {reason}")
            ports[pname] = extra_requested[pname]
        elif port_required_for_profiles(pdef, active_create_profiles):
            ports[pname] = allocate_free_port(int(pdef["default"]), already_chosen=chosen)
        else:
            continue
        chosen.add(ports[pname])
    for pname, pval in extra_requested.items():
        if pname not in ports:
            ok, reason = check_port_available(pval)
            if not ok or pval in chosen:
                raise ValueError(f"Requested extra port {pname}={pval} unavailable: {reason}")
            ports[pname] = pval
            chosen.add(pval)

    if args.dry_run:
        plan: dict[str, Any] = {
            "dry_run": True,
            "name": args.name,
            "stack": args.stack,
            "path": str(proj_path),
            "runtime": f"{rt_name}:{rt_ver}" if rt_name else "none",
            "webserver": ws,
            "database": db_engine,
            "db_mode": db_mode,
            "db_version": db_version or None,
            "mode": mode,
            "ports": ports,
        }
        if db_mode == "local":
            plan["local_db_volume"] = local_db_volume_name(args.name)
            plan["local_db_mount_path"] = db_volume_mount_path(db_engine, db_version)
        if app_version:
            plan["app_version"] = app_version
        if web_tag:
            plan["web_tag"] = web_tag
        print(json.dumps(plan, indent=2))
        return 0

    # Copy template and write metadata
    _copy_template(adapter, proj_path)
    cfg_path = proj_path / adapter.get("config_file", "dockerlab.yml")
    _update_yaml_metadata(
        cfg_path, args.name, args.stack, rt_name, rt_ver, ws, ports,
        db_engine=db_engine, db_mode=db_mode, db_version=db_version,
    )
    raw_after = load_yaml(cfg_path)
    if app_version:
        raw_after["app_version"] = app_version
    if web_tag and ws in ("nginx", "apache"):
        raw_after["webserver"] = {"type": ws, "tag": web_tag}
    save_yaml_atomic(cfg_path, raw_after)
    norm = normalize_project_config(load_yaml(cfg_path), adapter)

    # Ensure ONLY required shared infra services are up (never recreate healthy unrelated containers;
    # for `db_mode=local`, do NOT start shared MariaDB or PostgreSQL!)
    svcs = norm.get("services") or {}
    adapter_svcs = adapter.get("services") or {}
    needs_mdb = (db_engine == "mariadb" and db_mode == "shared")
    needs_pg = (db_engine == "postgres" and db_mode == "shared")
    needs_redis = svcs.get("redis", {}).get("enabled", adapter_svcs.get("redis", {}).get("enabled_default", False))
    ensure_infra_for_project(
        needs_mariadb=needs_mdb,
        needs_redis=needs_redis,
        needs_postgres=needs_pg,
        tools=args.tools,
    )

    ensure_shared_cache_volumes(adapter, os.getuid(), os.getgid())

    db_name = sanitize_sql_name(args.name, "_db") if db_engine != "none" else None
    db_user = sanitize_sql_name(args.name, "_user") if db_engine != "none" else None
    db_pass = generate_secret(28) if db_engine != "none" else None
    if needs_mdb and db_name and db_user and db_pass:
        create_project_db(db_name, db_user, db_pass)
        print(f"[OK] Created isolated MariaDB database '{db_name}' and user '{db_user}'.")
    elif needs_pg and db_name and db_user and db_pass:
        create_project_pg_db(db_name, db_user, db_pass)
        print(f"[OK] Created isolated PostgreSQL database '{db_name}' and role '{db_user}'.")
    elif db_mode == "local":
        _pull_if_missing(validate_tag(db_engine, db_version))
        print(f"[OK] Configured per-project local {db_engine}:{db_version} (volume={local_db_volume_name(args.name)}, mount={db_volume_mount_path(db_engine, db_version)}).")
    else:
        print(f"[INFO] Database engine set to 'none' (no database created for '{args.name}').")

    _sync_project_env(
        proj_path, adapter, norm, ports,
        db_name=db_name, db_user=db_user, db_password=db_pass,
    )
    print(f"[OK] Wrote {proj_path / '.env'} (mode 0600, secrets redacted).")

    # Run adapter post_create hook (e.g., download source for fresh mode)
    hook_env: dict[str, str] = {
        "DL_PROJECT_NAME": args.name,
        "DL_DB_ENGINE": db_engine,
        "DL_CREATE_MODE": mode,
        "DL_HOST_UID": str(os.getuid()),
        "DL_HOST_GID": str(os.getgid()),
    }
    if app_version:
        hook_env["DL_APP_VERSION"] = app_version
    run_adapter_hook(adapter, "post_create", proj_path, extra_env=hook_env)

    now = utc_now()
    entry = {
        "name": args.name,
        "stack": args.stack,
        "path": str(proj_path),
        "ports": ports,
        "state": "configured",
        "created_at": now,
        "last_started_at": None,
        "archived_at": None,
    }
    upsert_project(entry)
    print(f"[OK] Registered project '{args.name}' ({args.stack}) at {proj_path} with ports {ports}.")

    if not args.no_start and (proj_path / "compose.yml").is_file():
        return _start_project(args.name, tools=args.tools)
    return 0


def cmd_register(args: Any) -> int:
    proj_path = Path(args.path).expanduser().resolve()
    if not proj_path.is_dir():
        raise FileNotFoundError(f"Directory not found: {proj_path}")
    cfg_path = proj_path / "dockerlab.yml"
    if not cfg_path.is_file():
        raise FileNotFoundError(f"Missing dockerlab.yml in {proj_path}")
    raw_cfg = load_yaml(cfg_path)
    proj_meta = raw_cfg.get("project") if isinstance(raw_cfg.get("project"), dict) else {}
    stack = raw_cfg.get("stack") or proj_meta.get("type")
    if not stack:
        raise ValueError(f"Cannot detect stack from {cfg_path} (missing stack / project.type).")
    adapter = get_adapter(str(stack))
    norm = normalize_project_config(raw_cfg, adapter)
    name = norm["name"]
    if not name:
        raise ValueError(f"Cannot detect project name from {cfg_path}.")
    validate_project_name(name)

    env = read_env_file(proj_path / ".env")
    ports: dict[str, int] = {}
    for pdef in adapter.get("ports") or []:
        pname = pdef["name"]
        env_key = pdef["env_key"]
        if env.get(env_key, "").isdigit():
            ports[pname] = int(env[env_key])
        elif isinstance(norm["ports"].get(pname), int):
            ports[pname] = norm["ports"][pname]

    # Do NOT touch .env or containers (purely non-destructive read-only registration!)
    state = _detect_live_state({"state": "configured"}, proj_path)
    existing = get_project(name)
    now = utc_now()
    entry = {
        "name": name,
        "stack": str(stack),
        "path": str(proj_path),
        "ports": ports,
        "state": state,
        "created_at": existing["created_at"] if existing else now,
        "last_started_at": now if state == "running" else (existing.get("last_started_at") if existing else None),
        "archived_at": None,
    }
    upsert_project(entry)
    print(f"[OK] Registered '{name}' (stack={stack}, state={state}, ports={ports}) without modifying project files.")
    return 0


def _persist_allocated_ports(proj_path: Path, adapter: dict[str, Any], old_ports: dict[str, int], new_ports: dict[str, int]) -> None:
    if new_ports == old_ports:
        return
    cfg_path = proj_path / adapter.get("config_file", "dockerlab.yml")
    if cfg_path.is_file():
        raw_cfg = load_yaml(cfg_path)
        if isinstance(raw_cfg.get("ports"), dict) or not isinstance(raw_cfg.get("project"), dict):
            merged = dict(raw_cfg.get("ports") or {})
            merged.update(new_ports)
            raw_cfg["ports"] = merged
            save_yaml_atomic(cfg_path, raw_cfg)


def cmd_sync(args: Any) -> int:
    entry, proj_path, adapter, norm = _require_registered(args.name)
    old_ports = dict(entry.get("ports") or {})
    ports = dict(old_ports)
    _sync_project_env(proj_path, adapter, norm, ports)
    _persist_allocated_ports(proj_path, adapter, old_ports, ports)
    entry["ports"] = ports
    upsert_project(entry)
    print(f"[OK] Synchronized {proj_path / '.env'} from dockerlab.yml (existing DB password & secrets preserved).")
    return 0


def _start_project(name: str, tools: bool = False, skip_app_env_sync: bool = False) -> int:
    entry, proj_path, adapter, norm = _require_registered(name)
    svcs = norm.get("services") or {}
    adapter_svcs = adapter.get("services") or {}
    db_engine = norm.get("db_engine") or "none"
    db_mode = norm.get("db_mode") or ("none" if db_engine == "none" else "shared")
    needs_mdb = (db_engine == "mariadb" and db_mode == "shared")
    needs_pg = (db_engine == "postgres" and db_mode == "shared")
    needs_redis = svcs.get("redis", {}).get("enabled", adapter_svcs.get("redis", {}).get("enabled_default", False))
    ensure_infra_for_project(
        needs_mariadb=needs_mdb,
        needs_redis=needs_redis,
        needs_postgres=needs_pg,
        tools=tools,
    )
    ensure_shared_cache_volumes(adapter, os.getuid(), os.getgid())

    old_ports = dict(entry.get("ports") or {})
    ports = dict(old_ports)
    env = _sync_project_env(proj_path, adapter, norm, ports, skip_app_env_sync=skip_app_env_sync)
    _persist_allocated_ports(proj_path, adapter, old_ports, ports)
    profile = env.get("COMPOSE_PROFILES") or None

    run_cmd(project_compose_cmd(proj_path, profile, ["up", "-d"]), cwd=proj_path)

    if db_mode == "local" and db_engine != "none":
        compose_project = env.get("COMPOSE_PROJECT_NAME") or _default_compose_project_name(name)
        db_cname = wait_for_local_db_healthy(compose_project, wait_seconds=60)
        print(f"[OK] Local {db_engine} database healthy ({db_cname}).")

    # Check declared runtime extensions (generic!)
    rt = adapter.get("default_runtime") or {}
    if norm.get("runtime_extensions") and rt.get("extensions_check_cmd") and rt.get("service"):
        missing = check_runtime_extensions(
            proj_path, profile, rt["service"], rt["extensions_check_cmd"], norm["runtime_extensions"],
        )
        if missing:
            print(f"[WARN] Missing declared extensions in '{name}': {', '.join(missing)}", file=sys.stderr)
        else:
            print(f"[OK] All declared runtime extensions verified ({len(norm['runtime_extensions'])}).")

    # Proxy-free localhost healthcheck
    hc = adapter.get("healthcheck") or {}
    primary_port = next((ports[p["name"]] for p in (adapter.get("ports") or []) if p.get("primary") and p["name"] in ports), None)
    if primary_port and hc.get("path"):
        url = f"http://127.0.0.1:{primary_port}{hc['path']}"
        ok, code, msg = wait_for_http(url, hc.get("expected_codes") or [200])
        if ok:
            print(f"[OK] Healthcheck passed: http://127.0.0.1:{primary_port}/ (probe {hc['path']} -> HTTP {code})")
        else:
            print(f"[WARN] Healthcheck did not pass yet ({url} -> code={code}, {msg})", file=sys.stderr)

    entry["ports"] = ports
    entry["state"] = "running"
    entry["last_started_at"] = utc_now()
    entry["archived_at"] = None
    upsert_project(entry)

    run_adapter_hook(adapter, "post_start", proj_path, extra_env={"DL_PROJECT_NAME": name, "DL_APP_PORT": str(primary_port or "")}, check=False)
    return 0


def cmd_start(args: Any) -> int:
    return _start_project(args.name, tools=args.tools)


def cmd_stop(args: Any) -> int:
    entry, proj_path, adapter, _ = _require_registered(args.name)
    extra_p = adapter.get("allowed_webservers") or []
    run_cmd(project_compose_cmd_all_profiles(proj_path, ["stop"], extra_profiles=extra_p), cwd=proj_path)
    entry["state"] = "stopped"
    upsert_project(entry)
    print(f"[OK] Stopped '{args.name}' (containers and volumes preserved for fast start).")
    return 0


def cmd_restart(args: Any) -> int:
    entry, proj_path, adapter, norm = _require_registered(args.name)
    old_env = read_env_file(proj_path / ".env")
    old_profile = (old_env.get("COMPOSE_PROFILES") or "").strip()
    old_compose_project = old_env.get("COMPOSE_PROJECT_NAME") or _default_compose_project_name(args.name)

    old_ports = dict(entry.get("ports") or {})
    ports = dict(old_ports)
    env = _sync_project_env(proj_path, adapter, norm, ports)
    _persist_allocated_ports(proj_path, adapter, old_ports, ports)
    new_profile = (env.get("COMPOSE_PROFILES") or "").strip()
    profile = new_profile or None

    # Tear down stale/disabled-profile containers cleanly even if `dev sync` already updated .env (never pass -v)
    existing_containers = list_project_containers_by_label(old_compose_project)
    existing_services = {c["service"] for c in existing_containers if c.get("service")}
    target_services = list_active_services_for_profile(proj_path, profile)
    old_set = {p.strip() for p in old_profile.split(",") if p.strip()}
    new_set = {p.strip() for p in new_profile.split(",") if p.strip()}
    has_stale_service = bool(target_services and (existing_services - target_services))
    if old_set != new_set or has_stale_service:
        extra_p = [p for p in [*old_set, *(adapter.get("allowed_webservers") or [])] if p]
        run_cmd(project_compose_cmd_all_profiles(proj_path, ["down", "--remove-orphans"], extra_profiles=extra_p), cwd=proj_path)
    run_cmd(project_compose_cmd(proj_path, profile, ["up", "-d", "--force-recreate", "--remove-orphans"]), cwd=proj_path)
    entry["ports"] = ports
    entry["state"] = "running"
    entry["last_started_at"] = utc_now()
    upsert_project(entry)
    print(f"[OK] Restarted/recreated '{args.name}' cleanly (profile={new_profile or 'none'}).")
    return 0


def cmd_archive(args: Any) -> int:
    entry, proj_path, adapter, norm = _require_registered(args.name)
    env = read_env_file(proj_path / ".env")
    compose_project = env.get("COMPOSE_PROJECT_NAME") or _default_compose_project_name(args.name)
    edge_network = resolve_edge_network_name(proj_path, args.name, env)
    archive_dir = proj_path / ".dockerlab" / "archives"
    archive_dir.mkdir(parents=True, exist_ok=True)
    dump_file: str | None = None

    db_engine = norm.get("db_engine") or env.get("DB_ENGINE") or "mariadb"
    db_mode = norm.get("db_mode") or env.get("DB_MODE") or ("none" if db_engine == "none" else "shared")
    db_version = norm.get("db_version") or (shared_db_default_tag(db_engine) if db_engine in ("mariadb", "postgres") and db_mode == "shared" else "")
    if args.dump_db:
        if db_engine == "none":
            print(f"[INFO] Skipping database dump: project '{args.name}' uses db_engine=none.")
        else:
            db_name = env.get("DB_NAME", "")
            if not db_name:
                raise ValueError(f"DB_NAME is missing in {proj_path / '.env'}; cannot dump database.")
            local_cname: str | None = None
            if db_mode == "local":
                st_loc = local_db_status(compose_project)
                if st_loc["health"] != "healthy" or not st_loc["container"]:
                    raise RuntimeError(f"Local database service for '{args.name}' is not healthy (status={st_loc['status']}, health={st_loc['health']}).")
                local_cname = st_loc["container"]
            else:
                ensure_infra_for_project(
                    needs_mariadb=(db_engine == "mariadb"),
                    needs_postgres=(db_engine == "postgres"),
                )
            ts = utc_now().replace(":", "").replace("-", "")
            out_path = archive_dir / f"{args.name}-{ts}.sql.gz"
            dump_database_gz(
                db_name, out_path,
                db_engine=db_engine,
                db_mode=db_mode,
                container_name=local_cname,
                db_user=env.get("DB_USER") or None,
                db_password=env.get("DB_PASSWORD") or None,
                db_root_password=env.get("DB_ROOT_PASSWORD") or None,
            )
            dump_file = str(out_path)
            print(f"[OK] Database dumped ({db_engine}/{db_mode}) to {out_path} (mode 0600, {out_path.stat().st_size} bytes).")

    # Remove ephemeral containers across ALL profiles & empty edge network (NEVER pass -v!)
    extra_p = [p for p in [env.get("COMPOSE_PROFILES", ""), *(adapter.get("allowed_webservers") or [])] if p]
    run_cmd(project_compose_cmd_all_profiles(proj_path, ["down", "--remove-orphans"], extra_profiles=extra_p), cwd=proj_path)
    verify_project_torn_down(compose_project, edge_network)

    meta = {
        "name": args.name,
        "stack": entry["stack"],
        "archived_at": utc_now(),
        "runtime": f"{norm.get('runtime_name')}:{norm.get('runtime_version')}" if norm.get("runtime_name") else "none",
        "webserver": norm.get("webserver"),
        "db_engine": db_engine,
        "db_mode": db_mode,
        "db_version": db_version or None,
        "required_extensions": norm.get("runtime_extensions", []),
        "ports": entry.get("ports", {}),
        "dump_file": dump_file,
    }
    meta_path = proj_path / ".dockerlab" / "archive-meta.json"
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    entry["state"] = "archived"
    entry["archived_at"] = meta["archived_at"]
    upsert_project(entry)
    print(f"[OK] Archived '{args.name}' (verified 0 containers and edge network '{edge_network}' removed; source, dockerlab.yml, and volumes preserved).")
    return 0


def cmd_restore(args: Any) -> int:
    entry, proj_path, adapter, norm = _require_registered(args.name)
    env = read_env_file(proj_path / ".env")
    ports = dict(entry.get("ports") or {})
    # Re-check port availability on restore
    for pname, pval in list(ports.items()):
        ok, reason = check_port_available(pval, exclude_project=args.name)
        if not ok:
            raise ValueError(f"Port conflict restoring '{args.name}' ({pname}={pval}): {reason}")

    db_engine = norm.get("db_engine") or env.get("DB_ENGINE") or "mariadb"
    db_mode = norm.get("db_mode") or env.get("DB_MODE") or ("none" if db_engine == "none" else "shared")
    if args.restore_db:
        if db_engine == "none":
            raise ValueError(f"Project '{args.name}' uses db_engine=none; cannot restore a database dump.")
        meta_path = proj_path / ".dockerlab" / "archive-meta.json"
        if meta_path.is_file():
            try:
                ameta = json.loads(meta_path.read_text(encoding="utf-8"))
                meta_engine = str(ameta.get("db_engine") or "").strip().lower()
                if meta_engine and meta_engine != db_engine:
                    raise ValueError(
                        f"Database engine mismatch: archive-meta.json recorded '{meta_engine}', "
                        f"but project '{args.name}' is configured for '{db_engine}'."
                    )
                meta_mode = str(ameta.get("db_mode") or "").strip().lower()
                if meta_mode and meta_mode != db_mode:
                    print(
                        f"[WARN] Database mode differs: archive-meta.json recorded db_mode='{meta_mode}', "
                        f"but project '{args.name}' uses db_mode='{db_mode}'. Proceeding with '{db_mode}'.",
                        file=sys.stderr,
                    )
            except json.JSONDecodeError:
                pass
        dump_path = Path(args.restore_db).expanduser().resolve()
        db_name = env.get("DB_NAME", "")
        if not db_name:
            raise ValueError("DB_NAME missing in .env; cannot restore database.")
        local_cname: str | None = None
        if db_mode == "local":
            compose_project = env.get("COMPOSE_PROJECT_NAME") or _default_compose_project_name(args.name)
            st_loc = local_db_status(compose_project)
            if st_loc["health"] != "healthy":
                env = _sync_project_env(proj_path, adapter, norm, ports)
                run_cmd(project_compose_cmd(proj_path, env.get("COMPOSE_PROFILES") or None, ["up", "-d", "db"]), cwd=proj_path)
                local_cname = wait_for_local_db_healthy(compose_project, wait_seconds=60)
            else:
                local_cname = st_loc["container"]
        else:
            ensure_infra_for_project(
                needs_mariadb=(db_engine == "mariadb"),
                needs_postgres=(db_engine == "postgres"),
            )
        restore_database_gz(
            db_name, dump_path,
            db_engine=db_engine,
            db_mode=db_mode,
            container_name=local_cname,
            db_user=env.get("DB_USER") or None,
            db_password=env.get("DB_PASSWORD") or None,
            db_root_password=env.get("DB_ROOT_PASSWORD") or None,
        )
        print(f"[OK] Restored {db_engine} ({db_mode}) database '{db_name}' from {dump_path}.")

    if args.no_start:
        entry["state"] = "configured"
        entry["archived_at"] = None
        upsert_project(entry)
        print(f"[OK] Project '{args.name}' marked restored (--no-start).")
        return 0

    return _start_project(args.name, tools=False)


def cmd_delete(args: Any) -> int:
    entry, proj_path, adapter, norm = _require_registered(args.name)
    if args.confirm != args.name:
        raise ValueError(f"Explicit confirmation required: pass --confirm {args.name}")
    env = read_env_file(proj_path / ".env")
    db_engine = norm.get("db_engine") or env.get("DB_ENGINE") or "mariadb"
    db_mode = norm.get("db_mode") or env.get("DB_MODE") or ("none" if db_engine == "none" else "shared")
    local_vol = (env.get("LOCAL_DB_VOLUME") or "").strip() if db_mode == "local" else ""
    compose_project = env.get("COMPOSE_PROJECT_NAME") or _default_compose_project_name(args.name)
    edge_network = resolve_edge_network_name(proj_path, args.name, env)
    extra_p = [p for p in [env.get("COMPOSE_PROFILES", ""), *(adapter.get("allowed_webservers") or [])] if p]

    if args.runtime_only:
        run_cmd(project_compose_cmd_all_profiles(proj_path, ["down", "--remove-orphans"], extra_profiles=extra_p), cwd=proj_path)
        verify_project_torn_down(compose_project, edge_network)
        entry["state"] = "configured"
        upsert_project(entry)
        vol_note = f", local volume '{local_vol}'" if local_vol else ""
        print(f"[OK] Deleted runtime containers/edge network for '{args.name}' (source, DB [{db_engine}/{db_mode}]{vol_note}, and registry entry preserved).")
        return 0

    if args.purge_all:
        run_cmd(project_compose_cmd_all_profiles(proj_path, ["down", "--remove-orphans"], extra_profiles=extra_p), cwd=proj_path)
        verify_project_torn_down(compose_project, edge_network)
        shutil.rmtree(proj_path, ignore_errors=False)
        remove_project(args.name)
        if db_mode == "local" and local_vol:
            removed = remove_local_db_volume_safe(local_vol)
            db_note = (
                f"Removed per-project local volume '{local_vol}' (shared DB volumes untouched)."
                if removed else f"Local volume '{local_vol}' was already absent (shared DB volumes untouched)."
            )
        elif db_engine == "none":
            db_note = "No database volume touched (db_engine=none)."
        else:
            db_note = f"Shared {db_engine} volume and database were NOT deleted."
        print(f"[OK] Removed runtime, directory ({proj_path}), and registry entry for '{args.name}'. {db_note}")
        return 0

    raise ValueError("Specify either --runtime-only or --purge-all together with --confirm <name>.")


def cmd_list(args: Any) -> int:
    reg = load_registry()["projects"]
    if not reg:
        print("No registered projects.")
        return 0
    print(f"{'NAME':18s} {'STACK':12s} {'STATE':11s} {'PORTS':18s} PATH")
    for name in sorted(reg):
        entry = reg[name]
        if args.stack and entry.get("stack") != args.stack:
            continue
        state = _detect_live_state(entry, Path(entry["path"]))
        if args.state and state != args.state:
            continue
        ports_s = ",".join(f"{k}:{v}" for k, v in (entry.get("ports") or {}).items()) or "-"
        print(f"{name:18s} {entry.get('stack', '?'):12s} {state:11s} {ports_s:18s} {entry['path']}")
    return 0


def cmd_status(args: Any) -> int:
    if not args.name:
        return cmd_list(type("A", (), {"state": None, "stack": None})())
    entry, proj_path, adapter, norm = _require_registered(args.name)
    state = _detect_live_state(entry, proj_path)
    ports = entry.get("ports") or {}
    env = read_env_file(proj_path / ".env")
    profile = env.get("COMPOSE_PROFILES") or None
    rows = inspect_compose_containers(proj_path, profile) if (proj_path / "compose.yml").is_file() else []
    db_engine = norm.get("db_engine") or "none"
    db_mode = norm.get("db_mode") or ("none" if db_engine == "none" else "shared")
    db_ver = norm.get("db_version") or (shared_db_default_tag(db_engine) if db_engine in ("mariadb", "postgres") and db_mode == "shared" else "")
    if db_engine == "none":
        db_label = "none"
    elif db_mode == "local" and db_ver:
        db_label = f"{db_engine}:{db_ver} (local)"
    else:
        db_label = f"{db_engine} (shared)"
    print(json.dumps({
        "name": args.name,
        "stack": entry["stack"],
        "state": state,
        "path": str(proj_path),
        "source_dir": str(resolve_source_dir(proj_path, norm)),
        "runtime": f"{norm.get('runtime_name')}:{norm.get('runtime_version')}" if norm.get("runtime_name") else "none",
        "webserver": norm.get("webserver"),
        "db": db_label,
        "db_engine": db_engine,
        "db_mode": db_mode,
        "db_version": db_ver or None,
        "ports": ports,
        "containers": [
            {"name": r.get("Name"), "service": r.get("Service"), "state": r.get("State"), "status": r.get("Status")}
            for r in rows
        ],
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_logs(args: Any) -> int:
    _, proj_path, _, _ = _require_registered(args.name)
    env = read_env_file(proj_path / ".env")
    profile = env.get("COMPOSE_PROFILES") or None
    cmd_args = ["logs", "--tail", str(args.tail)]
    if args.service:
        cmd_args.append(args.service)
    run_cmd(project_compose_cmd(proj_path, profile, cmd_args), cwd=proj_path)
    return 0


def cmd_exec(args: Any) -> int:
    _, proj_path, _, _ = _require_registered(args.name)
    env = read_env_file(proj_path / ".env")
    profile = env.get("COMPOSE_PROFILES") or None
    cmd = list(args.cmd)
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]
    if not cmd:
        raise ValueError("Provide a command after `--`.")
    run_cmd(project_compose_cmd(proj_path, profile, ["exec", "-T", args.service, *cmd]), cwd=proj_path)
    return 0


def cmd_run(args: Any) -> int:
    _, proj_path, adapter, norm = _require_registered(args.name)
    hooks = adapter.get("hooks") or {}
    if args.hook not in hooks:
        avail = ", ".join(sorted(hooks)) or "(none)"
        raise ValueError(f"Unknown hook '{args.hook}' for stack '{adapter['stack']}'. Available: {avail}")
    return run_adapter_hook(
        adapter, args.hook, proj_path,
        extra_env={"DL_PROJECT_NAME": args.name, "DL_SOURCE_DIR": str(resolve_source_dir(proj_path, norm))},
    )


def _load_image_php_modules(image_tag: str) -> tuple[str, set[str]]:
    """Return (exact_php_version, lowercase_modules_set) for a dockerlab/php image."""
    res = run_cmd(
        [
            "docker", "run", "--rm", "--entrypoint", "php", image_tag,
            "-r",
            'echo PHP_VERSION . "\\n"; foreach (get_loaded_extensions() as $e) echo strtolower($e) . "\\n";',
        ],
        capture=True,
        check=True,
    )
    lines = [ln.strip() for ln in res.stdout.splitlines() if ln.strip()]
    return (lines[0] if lines else "unknown", set(lines[1:]))


def _get_php_block_mut(raw_cfg: dict[str, Any]) -> dict[str, Any]:
    if isinstance(raw_cfg.get("runtimes"), dict) and isinstance(raw_cfg["runtimes"].get("php"), dict):
        return raw_cfg["runtimes"]["php"]
    if isinstance(raw_cfg.get("php"), dict):
        return raw_cfg["php"]
    raw_cfg.setdefault("runtimes", {})
    raw_cfg["runtimes"]["php"] = {}
    return raw_cfg["runtimes"]["php"]


def cmd_php_list(args: Any) -> int:
    from .config import INFRA_DIR
    core_manifest = INFRA_DIR / "php" / "manifests" / "core.json"
    ext_manifest = INFRA_DIR / "php" / "manifests" / "extensions.json"
    core_exts = set()
    opt_exts: list[str] = []
    if core_manifest.is_file():
        cdata = json.loads(core_manifest.read_text(encoding="utf-8"))
        citems = cdata.get("extensions") or {}
        if isinstance(citems, dict):
            core_exts = {k.lower() for k in citems}
        elif isinstance(citems, list):
            for item in citems:
                if isinstance(item, dict):
                    core_exts.add(str(item.get("module") or item.get("name") or "").lower())
                else:
                    core_exts.add(str(item).lower())
    if ext_manifest.is_file():
        edata = json.loads(ext_manifest.read_text(encoding="utf-8"))
        opt_exts = sorted((edata.get("extensions") or {}).keys())

    # Map php versions -> registered project names (read-only)
    bound: dict[str, list[str]] = {}
    for pname, entry in sorted(load_registry()["projects"].items()):
        pp = Path(entry["path"])
        if not pp.is_dir():
            continue
        cfg_p = pp / "dockerlab.yml"
        if not cfg_p.is_file():
            continue
        try:
            raw = load_yaml(cfg_p)
            pver = str((raw.get("runtimes", {}).get("php", {}) or raw.get("php", {})).get("version") or "")
            if pver:
                bound.setdefault(pver, []).append(pname)
        except Exception:
            pass

    ires = run_cmd(
        ["docker", "images", "dockerlab/php", "--format", "{{.Repository}}:{{.Tag}}|{{.ID}}|{{.Size}}"],
        capture=True,
        check=True,
    )
    rows = [ln.strip() for ln in ires.stdout.splitlines() if ln.strip() and "<none>" not in ln]
    if not rows:
        print("No dockerlab/php images found.")
        return 0

    print(f"{'IMAGE':20s} {'PHP':8s} {'SIZE':7s} {'HASH':12s} {'CORE':6s} {'EXTENSIONS':38s} PROJECTS")
    for row in sorted(rows):
        tag, _, size = row.split("|", 2)
        ver_tag = tag.split(":", 1)[1] if ":" in tag else ""
        lres = run_cmd(
            ["docker", "inspect", tag, "--format", '{{index .Config.Labels "com.dockerlab.manifest.hash"}}'],
            capture=True,
            check=False,
        )
        mhash = (lres.stdout.strip() or "-")[:12]
        php_ver, mods = _load_image_php_modules(tag)
        # Count loaded core extensions (treat opcache / zend opcache synonymously)
        core_ok = 0
        for ce in core_exts:
            if ce in mods or (ce == "opcache" and "zend opcache" in mods):
                core_ok += 1
        ext_status = ",".join(f"{e}:{'on' if e.lower() in mods else 'off'}" for e in opt_exts)
        proj_list = bound.get(ver_tag, [])
        proj_s = f"{len(proj_list)} ({','.join(proj_list)})" if proj_list else "0"
        print(f"{tag:20s} {php_ver:8s} {size:7s} {mhash:12s} {core_ok}/{len(core_exts):<3d} {ext_status:38s} {proj_s}")
    return 0


def _project_php_version_and_modules(proj_path: Path, norm: dict[str, Any]) -> tuple[str, str, set[str]]:
    if norm.get("runtime_name") != "php":
        raise ValueError(f"Project '{norm['name']}' does not use a PHP runtime (runtime={norm.get('runtime_name')}).")
    ver = norm.get("runtime_version") or "8.4"
    image = f"dockerlab/php:{ver}"
    php_ver, mods = _load_image_php_modules(image)
    return image, php_ver, mods


def cmd_php_check(args: Any) -> int:
    _, proj_path, _, norm = _require_registered(args.name)
    image, php_ver, mods = _project_php_version_and_modules(proj_path, norm)
    declared = [str(e) for e in norm.get("runtime_extensions") or []]
    missing = [e for e in declared if e.lower() not in mods and not (e.lower() == "opcache" and "zend opcache" in mods)]
    print(f"Project: {args.name} | Image: {image} (PHP {php_ver})")
    print(f"Declared extensions ({len(declared)}): {', '.join(declared) or '(none)'}")
    if missing:
        print(f"[MISSING] {', '.join(missing)}", file=sys.stderr)
        return 1
    print("[OK] All declared extensions are installed in the shared image.")
    return 0


def cmd_php_enable(args: Any) -> int:
    ext = args.ext.strip().lower()
    entry, proj_path, adapter, norm = _require_registered(args.name)
    image, php_ver, mods = _project_php_version_and_modules(proj_path, norm)
    is_present = (ext in mods) or (ext == "opcache" and "zend opcache" in mods)
    if not is_present:
        print(f"[ERROR] Extension '{ext}' is NOT installed in {image} (PHP {php_ver}).", file=sys.stderr)
        print("To add it cleanly to DockerLab's shared image (never create per-project images):", file=sys.stderr)
        print(f"  1. Add '{ext}' to ~/DockerLab/infrastructure/php/manifests/extensions.json", file=sys.stderr)
        print(f"  2. Add installer script ~/DockerLab/infrastructure/php/extensions/{ext}.sh", file=sys.stderr)
        print(f"  3. Rebuild the same fixed tag: ~/DockerLab/infrastructure/php/scripts/build.sh --keep-prev {norm['runtime_version']}", file=sys.stderr)
        print(f"  4. Verify: ~/DockerLab/infrastructure/php/scripts/verify.sh", file=sys.stderr)
        return 1

    cfg_path = proj_path / adapter.get("config_file", "dockerlab.yml")
    raw_cfg = load_yaml(cfg_path)
    php_blk = _get_php_block_mut(raw_cfg)
    cur_exts = [str(e) for e in php_blk.get("extensions") or []]
    if ext not in {e.lower() for e in cur_exts}:
        cur_exts.append(ext)
        php_blk["extensions"] = cur_exts

    extra_overrides: dict[str, str] = {}
    if ext == "xdebug":
        php_blk["xdebug"] = True
        extra_overrides["XDEBUG_MODE"] = "develop"
    save_yaml_atomic(cfg_path, raw_cfg)

    new_norm = normalize_project_config(raw_cfg, adapter)
    ports = dict(entry.get("ports") or {})
    _sync_project_env(proj_path, adapter, new_norm, ports, extra_overrides=extra_overrides or None)
    print(f"[OK] Enabled '{ext}' in {cfg_path} (already present in {image}) and synced .env (secrets preserved).")
    if ext == "xdebug":
        print("[INFO] Set XDEBUG_MODE=develop in .env. Run `dev restart " + args.name + "` to activate.")
    elif ext == "redis":
        print("[INFO] Redis client extension is ready; configure your app's cache/drop-in without overwriting custom settings.")
    return 0


def cmd_php_disable(args: Any) -> int:
    ext = args.ext.strip().lower()
    entry, proj_path, adapter, norm = _require_registered(args.name)
    _project_php_version_and_modules(proj_path, norm)
    cfg_path = proj_path / adapter.get("config_file", "dockerlab.yml")
    raw_cfg = load_yaml(cfg_path)
    php_blk = _get_php_block_mut(raw_cfg)
    cur_exts = [str(e) for e in php_blk.get("extensions") or [] if str(e).lower() != ext]
    php_blk["extensions"] = cur_exts
    extra_overrides: dict[str, str] = {}
    if ext == "xdebug":
        php_blk["xdebug"] = False
        extra_overrides["XDEBUG_MODE"] = "off"
    save_yaml_atomic(cfg_path, raw_cfg)

    new_norm = normalize_project_config(raw_cfg, adapter)
    ports = dict(entry.get("ports") or {})
    _sync_project_env(proj_path, adapter, new_norm, ports, extra_overrides=extra_overrides or None)
    print(f"[OK] Disabled '{ext}' in {cfg_path} and synced .env (secrets preserved).")
    if ext == "xdebug":
        print("[INFO] Set XDEBUG_MODE=off in .env. Run `dev restart " + args.name + "` to apply.")
    return 0


def cmd_cleanup(args: Any) -> int:
    execute = bool(args.execute)
    want_unused = bool(getattr(args, "unused_images", False))
    want_all = not (args.containers or args.networks or args.dangling_images or want_unused)
    cands = list_cleanup_candidates()

    sel_c = cands["containers"] if (want_all or args.containers) else []
    sel_n = cands["networks"] if (want_all or args.networks) else []
    sel_i = cands["dangling_images"] if (want_all or args.dangling_images) else []

    # Image reference counting across ALL registered projects (running, stopped, configured, archived)
    projects = load_registry()["projects"]
    ref_info = collect_image_references(projects)
    ref_map: dict[str, list[dict[str, str]]] = ref_info["references"]
    unreadable: list[dict[str, str]] = ref_info["unreadable_projects"]
    local_imgs = list_tagged_local_images()
    base_imgs = protected_base_images([im["ref"] for im in local_imgs])

    referenced_custom: list[tuple[str, str, list[dict[str, str]]]] = []
    unused_custom: list[tuple[str, str]] = []
    for im in sorted(local_imgs, key=lambda x: x["ref"]):
        ref = im["ref"]
        if ref in base_imgs:
            continue
        if ref in ref_map:
            referenced_custom.append((ref, im["size"], ref_map[ref]))
        else:
            unused_custom.append((ref, im["size"]))

    mode = "EXECUTE" if execute else "DRY-RUN"
    print(f"=== DockerLab Safe Cleanup ({mode}) ===")
    print(f"Stopped ephemeral containers: {len(sel_c)}")
    for c in sel_c:
        print(f"  - {c['name']} ({c['id']}, {c['status']})")
    print(f"Empty edge networks: {len(sel_n)}")
    for n in sel_n:
        print(f"  - {n['name']} ({n['id']})")
    print(f"Dangling images: {len(sel_i)}")
    for i in sel_i:
        print(f"  - {i['id']} ({i['size']})")

    print(f"Referenced custom images (protected): {len(referenced_custom)}")
    for ref, size, users in referenced_custom:
        labels = ", ".join(f"{u['state']}: {u['project']}" for u in users)
        print(f"  - {ref} ({size})  [PROTECTED — referenced by {labels}]")

    print(f"Unused custom images (refcount=0): {len(unused_custom)}")
    for ref, size in unused_custom:
        print(f"  - {ref} ({size})")

    if unreadable:
        print("[WARN] Fail-safe active: unreadable/missing dockerlab.yml for project(s):", file=sys.stderr)
        for u in unreadable:
            print(f"  - {u['project']} ({u['state']}): {u['reason']}", file=sys.stderr)

    if not execute:
        print("[DRY-RUN] No resources were removed. Pass --execute to remove ephemeral items (add --unused-images explicitly to remove refcount=0 custom tags).")
        return 0

    if want_unused and ref_info["fail_safe"]:
        print("[ERROR] Refusing to remove unused custom images because one or more registered projects could not be inspected (fail-safe).", file=sys.stderr)
        return 1

    for c in sel_c:
        run_cmd(["docker", "rm", c["id"]])
    for n in sel_n:
        run_cmd(["docker", "network", "rm", n["name"]])
    for i in sel_i:
        run_cmd(["docker", "image", "rm", i["id"]])

    if want_unused:
        for ref, _ in unused_custom:
            print(f"[INFO] Removing unused custom image (refcount=0): {ref}")
            run_cmd(["docker", "rmi", ref])
    elif unused_custom:
        print("[INFO] Unused custom images were NOT removed (pass --unused-images explicitly to remove them).")

    print("[OK] Safe cleanup complete (volumes, shared services, base images, and referenced custom images were untouched).")
    return 0


# ---------------- Online DB Snapshots (MariaDB & PostgreSQL) ----------------

_SNAPSHOT_LABEL_RE = re.compile(r"^[a-zA-Z0-9_-]{1,32}$")
_MANAGED_SERVICES = {"redis"}
_REDIS_INFRA_KEYS = {
    "REDIS_CLIENT", "REDIS_HOST", "REDIS_PORT", "REDIS_PASSWORD", "REDIS_USERNAME",
    "REDIS_DB", "REDIS_CACHE_DB", "REDIS_DATABASE", "REDIS_PREFIX", "REDIS_URL",
}
_REDIS_DRIVER_KEYS = {
    "CACHE_STORE", "CACHE_DRIVER", "SESSION_DRIVER", "QUEUE_CONNECTION", "BROADCAST_CONNECTION",
}


def _snapshots_dir(proj_path: Path) -> Path:
    return proj_path / ".dockerlab" / "snapshots"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _read_src_git_meta(proj_path: Path, norm: dict[str, Any] | None = None) -> dict[str, str | None]:
    src = resolve_source_dir(proj_path, norm)
    if not (src / ".git").exists():
        return {"git_branch": None, "git_commit": None}
    b = run_cmd(["git", "-C", str(src), "rev-parse", "--abbrev-ref", "HEAD"], capture=True, check=False)
    c = run_cmd(["git", "-C", str(src), "rev-parse", "--short", "HEAD"], capture=True, check=False)
    return {
        "git_branch": b.stdout.strip() if b.returncode == 0 else None,
        "git_commit": c.stdout.strip() if c.returncode == 0 else None,
    }


def _write_json_0600(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def _resolve_snapshot_pair(proj_path: Path, id_or_path: str) -> tuple[str, Path, Path]:
    """Strictly restrict snapshot access to <project>/.dockerlab/snapshots/ (rejects traversal)."""
    sdir = _snapshots_dir(proj_path).resolve()
    raw = id_or_path.strip()
    if not raw:
        raise ValueError("Snapshot id or path is required.")
    candidate = Path(raw)
    if candidate.is_absolute():
        target = candidate.resolve()
    elif "/" in raw or "\\" in raw or ".." in raw:
        target = (proj_path / raw).resolve()
    else:
        name = raw
        if name.endswith(".sql.gz"):
            name = name[:-7]
        elif name.endswith(".meta.json"):
            name = name[:-10]
        target = (sdir / f"{name}.sql.gz").resolve()

    if target.parent != sdir:
        raise ValueError(f"Snapshot path '{id_or_path}' is outside allowed directory: {sdir}")

    fname = target.name
    if fname.endswith(".sql.gz"):
        snap_id = fname[:-7]
    elif fname.endswith(".meta.json"):
        snap_id = fname[:-10]
    else:
        snap_id = fname
    gz_path = sdir / f"{snap_id}.sql.gz"
    meta_path = sdir / f"{snap_id}.meta.json"
    if not gz_path.is_file() or not meta_path.is_file():
        raise FileNotFoundError(f"Snapshot '{snap_id}' not found in {sdir}")
    return snap_id, gz_path, meta_path


def _human_size(n: int) -> str:
    val = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if val < 1024 or unit == "GB":
            return f"{int(val)}B" if unit == "B" else f"{val:.1f}{unit}"
        val /= 1024.0
    return f"{n}B"


def cmd_snapshot_create(args: Any) -> int:
    entry, proj_path, _, norm = _require_registered(args.name)
    env = read_env_file(proj_path / ".env")
    db_engine = norm.get("db_engine") or env.get("DB_ENGINE") or "none"
    db_mode = norm.get("db_mode") or env.get("DB_MODE") or ("none" if db_engine == "none" else "shared")
    db_version = norm.get("db_version") or (shared_db_default_tag(db_engine) if db_engine in ("mariadb", "postgres") and db_mode == "shared" else "")
    if db_engine == "none":
        raise ValueError(f"Project '{args.name}' uses db_engine=none; cannot create a database snapshot.")
    db_name = env.get("DB_NAME", "")
    if not db_name:
        raise ValueError(f"DB_NAME is missing in {proj_path / '.env'}; cannot create snapshot.")

    label = (args.label or "").strip()
    if label and not _SNAPSHOT_LABEL_RE.fullmatch(label):
        raise ValueError(f"Invalid snapshot label '{label}'. Allowed: letters, digits, underscore, hyphen (max 32).")

    # Verify required DB container is healthy WITHOUT stopping or restarting anything
    local_cname: str | None = None
    if db_mode == "local":
        compose_project = env.get("COMPOSE_PROJECT_NAME") or _default_compose_project_name(args.name)
        st_loc = local_db_status(compose_project)
        if st_loc["health"] != "healthy" or not st_loc["container"]:
            raise RuntimeError(f"Local database service for '{args.name}' is not healthy (status={st_loc['status']}, health={st_loc['health']}). Start it first.")
        local_cname = st_loc["container"]
    else:
        st = infra_status()
        cname = "dockerlab-postgres" if db_engine == "postgres" else "dockerlab-mariadb"
        if st.get(cname, {}).get("health") != "healthy":
            raise RuntimeError(f"Required database service '{cname}' is not healthy ({st.get(cname, {}).get('status', 'absent')}). Start it first.")

    ts_iso = utc_now()
    ts_slug = ts_iso.replace(":", "").replace("-", "").replace("+0000", "Z")
    snap_id = f"{ts_slug}-{label}" if label else ts_slug
    sdir = _snapshots_dir(proj_path)
    sdir.mkdir(parents=True, exist_ok=True)
    gz_path = sdir / f"{snap_id}.sql.gz"
    meta_path = sdir / f"{snap_id}.meta.json"
    if gz_path.exists() or meta_path.exists():
        raise ValueError(f"Snapshot '{snap_id}' already exists; choose a different --label or wait a second.")

    dump_database_gz(
        db_name, gz_path,
        db_engine=db_engine,
        db_mode=db_mode,
        container_name=local_cname,
        db_user=env.get("DB_USER") or None,
        db_password=env.get("DB_PASSWORD") or None,
        db_root_password=env.get("DB_ROOT_PASSWORD") or None,
    )
    os.chmod(gz_path, 0o600)
    digest = _sha256_file(gz_path)
    size_bytes = gz_path.stat().st_size
    git_meta = _read_src_git_meta(proj_path, norm)

    meta = {
        "id": snap_id,
        "created_at": ts_iso,
        "label": label or None,
        "project": args.name,
        "stack": entry["stack"],
        "db_engine": db_engine,
        "db_mode": db_mode,
        "db_version": db_version or None,
        "sha256": digest,
        "size_bytes": size_bytes,
        "runtime": f"{norm.get('runtime_name')}:{norm.get('runtime_version')}" if norm.get("runtime_name") else "none",
        "webserver": norm.get("webserver"),
        "git_branch": git_meta["git_branch"],
        "git_commit": git_meta["git_commit"],
    }
    _write_json_0600(meta_path, meta)
    print(f"[OK] Online snapshot '{snap_id}' created ({db_engine}/{db_mode}, {_human_size(size_bytes)}, sha256={digest[:12]}, mode 0600).")
    return 0


def cmd_snapshot_list(args: Any) -> int:
    _, proj_path, _, _ = _require_registered(args.name)
    sdir = _snapshots_dir(proj_path)
    if not sdir.is_dir():
        print(f"No snapshots found for '{args.name}'.")
        return 0
    items: list[dict[str, Any]] = []
    for mp in sdir.glob("*.meta.json"):
        try:
            items.append(json.loads(mp.read_text(encoding="utf-8")))
        except Exception:
            continue
    if not items:
        print(f"No snapshots found for '{args.name}'.")
        return 0
    items.sort(key=lambda m: str(m.get("created_at") or ""), reverse=True)
    print(f"{'ID':30s} {'CREATED':25s} {'LABEL':14s} {'ENGINE':9s} {'SIZE':8s} {'GIT':16s} SHA256")
    for m in items:
        git_s = f"{m['git_branch']}@{m['git_commit']}" if m.get("git_commit") else "-"
        print(
            f"{str(m.get('id', '?')):30s} "
            f"{str(m.get('created_at', '-')):25s} "
            f"{str(m.get('label') or '-'):14s} "
            f"{str(m.get('db_engine', '-')):9s} "
            f"{_human_size(int(m.get('size_bytes') or 0)):8s} "
            f"{git_s[:16]:16s} "
            f"{str(m.get('sha256', '-'))[:12]}"
        )
    return 0


def cmd_snapshot_restore(args: Any) -> int:
    _, proj_path, _, norm = _require_registered(args.name)
    if args.confirm != args.name:
        raise ValueError(f"Explicit confirmation required: pass --confirm {args.name}")
    snap_id, gz_path, meta_path = _resolve_snapshot_pair(proj_path, args.snapshot)
    meta = json.loads(meta_path.read_text(encoding="utf-8"))

    env = read_env_file(proj_path / ".env")
    db_engine = norm.get("db_engine") or env.get("DB_ENGINE") or "none"
    db_mode = norm.get("db_mode") or env.get("DB_MODE") or ("none" if db_engine == "none" else "shared")
    meta_engine = str(meta.get("db_engine") or "").strip().lower()
    meta_mode = str(meta.get("db_mode") or "").strip().lower()
    if db_engine == "none":
        raise ValueError(f"Project '{args.name}' uses db_engine=none; cannot restore snapshot.")
    if meta_engine and meta_engine != db_engine:
        raise ValueError(f"Database engine mismatch: snapshot '{snap_id}' is '{meta_engine}', project uses '{db_engine}'.")
    if meta_mode and meta_mode != db_mode:
        print(
            f"[WARN] Database mode differs: snapshot '{snap_id}' recorded db_mode='{meta_mode}', "
            f"but project '{args.name}' uses db_mode='{db_mode}'. Proceeding with '{db_mode}'.",
            file=sys.stderr,
        )

    expected_sha = str(meta.get("sha256") or "")
    actual_sha = _sha256_file(gz_path)
    if not expected_sha or actual_sha != expected_sha:
        raise RuntimeError(f"SHA-256 verification failed for snapshot '{snap_id}' (expected {expected_sha[:12]}, got {actual_sha[:12]}).")

    db_name = env.get("DB_NAME", "")
    if not db_name:
        raise ValueError(f"DB_NAME missing in {proj_path / '.env'}; cannot restore snapshot.")

    local_cname: str | None = None
    if db_mode == "local":
        compose_project = env.get("COMPOSE_PROJECT_NAME") or _default_compose_project_name(args.name)
        st_loc = local_db_status(compose_project)
        if st_loc["health"] != "healthy" or not st_loc["container"]:
            raise RuntimeError(f"Local database service for '{args.name}' is not healthy. Start it first.")
        local_cname = st_loc["container"]
    else:
        st = infra_status()
        cname = "dockerlab-postgres" if db_engine == "postgres" else "dockerlab-mariadb"
        if st.get(cname, {}).get("health") != "healthy":
            raise RuntimeError(f"Required database service '{cname}' is not healthy. Start it first.")

    restore_database_gz(
        db_name, gz_path,
        db_engine=db_engine,
        db_mode=db_mode,
        container_name=local_cname,
        db_user=env.get("DB_USER") or None,
        db_password=env.get("DB_PASSWORD") or None,
        db_root_password=env.get("DB_ROOT_PASSWORD") or None,
    )
    print(f"[OK] Restored snapshot '{snap_id}' into {db_engine} ({db_mode}) database '{db_name}' (sha256 verified: {actual_sha[:12]}).")
    return 0


def cmd_snapshot_delete(args: Any) -> int:
    _, proj_path, _, _ = _require_registered(args.name)
    if args.confirm != args.name:
        raise ValueError(f"Explicit confirmation required: pass --confirm {args.name}")
    snap_id, gz_path, meta_path = _resolve_snapshot_pair(proj_path, args.snapshot)
    gz_path.unlink()
    meta_path.unlink()
    print(f"[OK] Deleted snapshot '{snap_id}' ({gz_path.name} + {meta_path.name}).")
    return 0


# ---------------- Mid-project Optional Services ----------------

def _find_active_redis_keys(app_env_path: Path) -> list[str]:
    """Return ONLY key names referencing Redis in src/.env (never return values or secrets)."""
    if not app_env_path.is_file():
        return []
    hits: list[str] = []
    for raw in app_env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        key = k.strip()
        val = v.strip().strip('"').strip("'").lower()
        if key in _REDIS_INFRA_KEYS:
            continue
        if key in _REDIS_DRIVER_KEYS and "redis" in val:
            hits.append(key)
        elif key == "WP_REDIS_DISABLED" and val in ("false", "0", "no"):
            hits.append(key)
        elif val in ("redis", "predis", "phpredis"):
            hits.append(key)
    return sorted(set(hits))


def cmd_service_list(args: Any) -> int:
    _, proj_path, adapter, norm = _require_registered(args.name)
    svcs = norm.get("services") or {}
    adapter_svcs = adapter.get("services") or {}
    db_engine = norm.get("db_engine") or "none"
    db_mode = norm.get("db_mode") or ("none" if db_engine == "none" else "shared")
    redis_enabled = bool(svcs.get("redis", {}).get("enabled", adapter_svcs.get("redis", {}).get("enabled_default", False)))
    st = infra_status()
    env = read_env_file(proj_path / ".env")
    compose_project = env.get("COMPOSE_PROJECT_NAME") or _default_compose_project_name(args.name)
    loc_info = local_db_status(compose_project) if db_mode == "local" else None

    mdb_info = loc_info if (db_engine == "mariadb" and loc_info) else st.get("dockerlab-mariadb", {})
    pg_info = loc_info if (db_engine == "postgres" and loc_info) else st.get("dockerlab-postgres", {})

    rows = [
        ("mariadb", db_engine == "mariadb", db_mode if db_engine == "mariadb" else "-", mdb_info),
        ("postgres", db_engine == "postgres", db_mode if db_engine == "postgres" else "-", pg_info),
        ("redis", redis_enabled, "shared" if redis_enabled else "-", st.get("dockerlab-redis", {})),
    ]
    print(f"Project: {args.name} ({proj_path})")
    print(f"{'SERVICE':12s} {'PROJECT':10s} {'MODE':8s} {'CONTAINER':12s} HEALTH")
    for sname, enabled, smode, info in rows:
        print(f"{sname:12s} {'enabled' if enabled else 'disabled':10s} {smode:8s} {info.get('status', 'absent'):12s} {info.get('health', 'none')}")
    return 0


def cmd_service_add(args: Any) -> int:
    svc = args.service.strip().lower()
    if svc not in _MANAGED_SERVICES:
        raise ValueError(f"Unsupported service '{svc}'. Manageable services: {', '.join(sorted(_MANAGED_SERVICES))}")
    entry, proj_path, adapter, norm = _require_registered(args.name)
    cfg_path = proj_path / adapter.get("config_file", "dockerlab.yml")
    raw_cfg = load_yaml(cfg_path)
    raw_cfg.setdefault("services", {})
    r_blk = raw_cfg["services"].get("redis") if isinstance(raw_cfg["services"].get("redis"), dict) else {}
    r_blk["enabled"] = True
    r_blk.setdefault("mode", "shared")
    r_blk.setdefault("db_index", 0)
    r_blk.setdefault("prefix_ref", "REDIS_PREFIX")
    raw_cfg["services"]["redis"] = r_blk

    # For PHP runtimes, register `redis` extension if installed in the shared image (no duplicate)
    php_note = ""
    if norm.get("runtime_name") == "php":
        image = f"dockerlab/php:{norm.get('runtime_version') or '8.4'}"
        _, mods = _load_image_php_modules(image)
        if "redis" in mods:
            php_blk = _get_php_block_mut(raw_cfg)
            cur_exts = [str(e) for e in php_blk.get("extensions") or []]
            if "redis" not in {e.lower() for e in cur_exts}:
                cur_exts.append("redis")
                php_blk["extensions"] = cur_exts
                php_note = f" (registered 'redis' in runtimes.php.extensions; verified in {image})"

    save_yaml_atomic(cfg_path, raw_cfg)
    ensure_redis_up()
    new_norm = normalize_project_config(raw_cfg, adapter)
    ports = dict(entry.get("ports") or {})
    _sync_project_env(proj_path, adapter, new_norm, ports)
    print(f"[OK] Enabled 'redis' for '{args.name}' and synced .env (APP_KEY/APP_SECRET/DB_PASSWORD preserved, mode 0600){php_note}.")
    hint = ((adapter.get("service_hints") or {}).get("redis")) or ""
    if hint:
        print(f"[HINT] {hint.replace('<project>', args.name)}")
    return 0


def cmd_service_remove(args: Any) -> int:
    svc = args.service.strip().lower()
    if svc not in _MANAGED_SERVICES:
        raise ValueError(f"Unsupported service '{svc}'. Manageable services: {', '.join(sorted(_MANAGED_SERVICES))}")
    entry, proj_path, adapter, norm = _require_registered(args.name)
    active_keys = _find_active_redis_keys(resolve_source_dir(proj_path, norm) / ".env")
    if active_keys and not args.force:
        print(
            f"[ERROR] Active Redis references detected in src/.env (keys only: {', '.join(active_keys)}).\n"
            f"Update those keys first or re-run with --force to disable Redis in dockerlab.yml anyway.",
            file=sys.stderr,
        )
        return 1

    cfg_path = proj_path / adapter.get("config_file", "dockerlab.yml")
    raw_cfg = load_yaml(cfg_path)
    raw_cfg.setdefault("services", {})
    r_blk = raw_cfg["services"].get("redis") if isinstance(raw_cfg["services"].get("redis"), dict) else {}
    r_blk["enabled"] = False
    r_blk.setdefault("mode", "shared")
    raw_cfg["services"]["redis"] = r_blk
    save_yaml_atomic(cfg_path, raw_cfg)

    new_norm = normalize_project_config(raw_cfg, adapter)
    ports = dict(entry.get("ports") or {})
    _sync_project_env(proj_path, adapter, new_norm, ports)
    print(f"[OK] Disabled 'redis' for '{args.name}' and cleared REDIS_* in .env (shared dockerlab-redis container untouched).")
    return 0


# ---------------- Official Image Policy, Web Switch & Safe Upgrade ----------------

def _age_label(seconds: int) -> str:
    if seconds < 0:
        return "unknown"
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m"
    return f"{seconds // 3600}h{(seconds % 3600) // 60}m"


def cmd_images_tags(args: Any) -> int:
    res = fetch_service_tags(args.service, refresh=bool(args.refresh))
    tags = list(res.get("tags") or [])[: max(1, int(args.limit))]
    if args.json:
        out = dict(res)
        out["tags"] = tags
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0
    if res.get("warning"):
        print(f"[WARN] {res['warning']}", file=sys.stderr)
    src = f"cache (age {_age_label(int(res.get('age_seconds', -1)))})" if res.get("from_cache") else "docker-hub (refreshed)"
    if res.get("stale"):
        src = f"stale cache (age {_age_label(int(res.get('age_seconds', -1)))})"
    print(f"Service: {res['service']} | Repo: {res['repository']} | Default: {res['default_tag']} | Source: {src}")
    if not tags:
        print("(no matching pinned tags found)")
        return 0
    print(f"{'TAG':28s} UPDATED")
    for t in tags:
        mark = "  (default)" if t["name"] == res["default_tag"] else ""
        print(f"{t['name']:28s} {t.get('last_updated', '-')}{mark}")
    return 0


def _count_htaccess_rules(path: Path) -> int:
    if not path.is_file():
        return 0
    count = 0
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if s and not s.startswith("#"):
            count += 1
    return count


def _probe_project_health(proj_path: Path, adapter: dict[str, Any], ports: dict[str, int]) -> tuple[bool, int | None, str]:
    hc = adapter.get("healthcheck") or {}
    primary_port = next((ports[p["name"]] for p in (adapter.get("ports") or []) if p.get("primary") and p["name"] in ports), None)
    if not primary_port:
        return True, 200, "no_primary_port"
    # Probe /healthz on official webservers first (works even before an app like Laravel/WP is installed)
    probe_path = "/healthz" if (adapter.get("allowed_webservers") and "none" not in (adapter.get("allowed_webservers") or [])) else (hc.get("path") or "/healthz")
    url = f"http://127.0.0.1:{primary_port}{probe_path}"
    return wait_for_http(url, [200], retries=25, delay=0.5)


def _set_webserver_in_yaml(cfg_path: Path, ws_type: str, ws_tag: str) -> None:
    raw = load_yaml(cfg_path)
    raw["webserver"] = {"type": ws_type, "tag": ws_tag}
    save_yaml_atomic(cfg_path, raw)


def _pull_if_missing(image: str) -> None:
    if run_cmd(["docker", "image", "inspect", image], capture=True, check=False).returncode != 0:
        print(f"[INFO] Pulling official image '{image}' ...")
        run_cmd(["docker", "pull", image])


def cmd_web_switch(args: Any, _healthcheck_fn: Any = None) -> int:
    entry, proj_path, adapter, norm = _require_registered(args.name)
    target_ws = args.webserver.strip().lower()
    allowed_ws = [str(w).lower() for w in (adapter.get("allowed_webservers") or ["none"])]
    if target_ws not in allowed_ws or target_ws == "none":
        raise ValueError(f"Unsupported webserver '{target_ws}' for stack '{adapter['stack']}'. Allowed: {', '.join(w for w in allowed_ws if w != 'none') or 'none'}")

    old_ws = (norm.get("webserver") or "none").lower()
    if is_legacy_baked_web_project(proj_path, old_ws) or is_legacy_baked_web_project(proj_path, target_ws):
        raise RuntimeError(
            f"Project '{args.name}' uses a legacy baked webserver image (e.g., dockerlab/{old_ws}:stable) "
            f"without read-only base config mounts. Legacy projects are never modified automatically."
        )

    if args.tag:
        target_image = validate_tag(target_ws, args.tag)
        target_tag = args.tag.strip()
    else:
        target_tag, target_image = default_image_for(target_ws)

    # Read current tag from dockerlab.yml / .env
    old_env = read_env_file(proj_path / ".env")
    old_key = "WEB_IMAGE_NGINX" if old_ws == "nginx" else "WEB_IMAGE_APACHE"
    old_img = old_env.get(old_key) or default_image_for(old_ws)[1]
    old_tag = norm.get("webserver_tag") or (old_img.split(":", 1)[1] if ":" in old_img else "")

    if old_ws == target_ws and old_tag == target_tag:
        print(f"[OK] Project '{args.name}' is already running {target_image}.")
        return 0

    # .htaccess parity hints (purely data-driven from adapter.json)
    ht_rel = adapter.get("htaccess_path")
    hints = adapter.get("web_switch_hints") or {}
    if old_ws == "apache" and target_ws == "nginx":
        if ht_rel:
            src_dir = resolve_source_dir(proj_path, norm)
            ht_sub = ht_rel[4:] if ht_rel.startswith("src/") else ht_rel
            ht_path = src_dir / ht_sub
            rules = _count_htaccess_rules(ht_path)
            if rules > 0:
                print(f"[WARN] Detected {rules} active rule line(s) in {ht_rel}.", file=sys.stderr)
        if hints.get("to_nginx"):
            print(f"[WARN] {hints['to_nginx']}", file=sys.stderr)
    elif old_ws == "nginx" and target_ws == "apache":
        if ht_rel and not (proj_path / ht_rel).is_file():
            print(f"[INFO] {ht_rel} not found yet.")
        if hints.get("to_apache"):
            print(f"[HINT] {hints['to_apache']}")

    _pull_if_missing(target_image)

    # Config Test Gate BEFORE touching live project config or containers
    cfg_path = proj_path / adapter.get("config_file", "dockerlab.yml")
    edge_net = resolve_edge_network_name(proj_path, args.name)
    ok_cfg, cfg_out = run_web_config_test(proj_path, target_ws, target_image, edge_network=edge_net)
    if not ok_cfg:
        raise RuntimeError(f"Config test failed for '{target_image}' (no live changes made):\n{cfg_out}")
    print(f"[OK] Config test gate passed for {target_image}.")

    # Apply switch (do NOT touch php container!)
    ports = dict(entry.get("ports") or {})
    try:
        _set_webserver_in_yaml(cfg_path, target_ws, target_tag)
        new_norm = normalize_project_config(load_yaml(cfg_path), adapter)
        new_env = _sync_project_env(proj_path, adapter, new_norm, ports)
        new_profile = new_env.get("COMPOSE_PROFILES") or None

        if old_ws != target_ws:
            run_cmd(project_compose_cmd(proj_path, old_ws, ["stop", old_ws]), cwd=proj_path, check=False)
            run_cmd(project_compose_cmd(proj_path, old_ws, ["rm", "-f", old_ws]), cwd=proj_path, check=False)
        run_cmd(project_compose_cmd(proj_path, new_profile, ["up", "-d", "--no-deps", "--force-recreate", target_ws]), cwd=proj_path)

        hc_fn = _healthcheck_fn or _probe_project_health
        ok_hc, code, msg = hc_fn(proj_path, adapter, ports)
        if not ok_hc:
            raise RuntimeError(f"Healthcheck failed after switching to {target_image} (code={code}, {msg}).")
    except Exception as exc:
        print(f"[ERROR] Web switch failed ({exc}). Rolling back to {old_ws}:{old_tag} ...", file=sys.stderr)
        _set_webserver_in_yaml(cfg_path, old_ws, old_tag)
        rb_norm = normalize_project_config(load_yaml(cfg_path), adapter)
        rb_env = _sync_project_env(proj_path, adapter, rb_norm, ports)
        rb_profile = rb_env.get("COMPOSE_PROFILES") or None
        if target_ws != old_ws:
            run_cmd(project_compose_cmd(proj_path, target_ws, ["stop", target_ws]), cwd=proj_path, check=False)
            run_cmd(project_compose_cmd(proj_path, target_ws, ["rm", "-f", target_ws]), cwd=proj_path, check=False)
        run_cmd(project_compose_cmd(proj_path, rb_profile, ["up", "-d", "--no-deps", "--force-recreate", old_ws]), cwd=proj_path, check=False)
        ok_rb, rb_code, _ = _probe_project_health(proj_path, adapter, ports)
        rb_state = f"healthy (HTTP {rb_code})" if ok_rb else f"unhealthy (code={rb_code})"
        print(f"[ROLLBACK] Restored {old_ws}:{old_tag} -> {rb_state}.", file=sys.stderr)
        return 1

    print(f"[OK] Switched '{args.name}' from {old_ws}:{old_tag} to {target_ws}:{target_tag} (PHP container untouched, secrets preserved).")
    return 0


def cmd_upgrade_web(args: Any, _healthcheck_fn: Any = None) -> int:
    entry, proj_path, adapter, norm = _require_registered(args.name)
    ws = (norm.get("webserver") or "none").lower()
    if ws not in ("nginx", "apache"):
        raise ValueError(f"Project '{args.name}' does not use nginx/apache (webserver={ws}).")

    if is_legacy_baked_web_project(proj_path, ws):
        raise RuntimeError(
            f"Project '{args.name}' uses a legacy baked webserver image (e.g., dockerlab/{ws}:stable) "
            f"without read-only base config mounts. Legacy projects are never modified automatically."
        )

    target_image = validate_tag(ws, args.tag)
    target_tag = args.tag.strip()

    old_env = read_env_file(proj_path / ".env")
    env_key = "WEB_IMAGE_NGINX" if ws == "nginx" else "WEB_IMAGE_APACHE"
    old_img = old_env.get(env_key) or default_image_for(ws)[1]
    old_tag = norm.get("webserver_tag") or (old_img.split(":", 1)[1] if ":" in old_img else "")

    if old_tag == target_tag:
        print(f"[OK] Project '{args.name}' webserver is already on {target_image} (no changes made).")
        return 0

    _pull_if_missing(target_image)

    # Config Test Gate BEFORE touching live config or container
    cfg_path = proj_path / adapter.get("config_file", "dockerlab.yml")
    edge_net = resolve_edge_network_name(proj_path, args.name)
    ok_cfg, cfg_out = run_web_config_test(proj_path, ws, target_image, edge_network=edge_net)
    if not ok_cfg:
        raise RuntimeError(f"Config test failed for '{target_image}' (no live changes made):\n{cfg_out}")
    print(f"[OK] Config test gate passed for {target_image}.")

    ports = dict(entry.get("ports") or {})
    try:
        _set_webserver_in_yaml(cfg_path, ws, target_tag)
        new_norm = normalize_project_config(load_yaml(cfg_path), adapter)
        new_env = _sync_project_env(proj_path, adapter, new_norm, ports)
        new_profile = new_env.get("COMPOSE_PROFILES") or None

        # Recreate ONLY the webserver container — NEVER restart php!
        run_cmd(project_compose_cmd(proj_path, new_profile, ["up", "-d", "--no-deps", "--force-recreate", ws]), cwd=proj_path)

        hc_fn = _healthcheck_fn or _probe_project_health
        ok_hc, code, msg = hc_fn(proj_path, adapter, ports)
        if not ok_hc:
            raise RuntimeError(f"Healthcheck failed after upgrading to {target_image} (code={code}, {msg}).")
    except Exception as exc:
        print(f"[ERROR] Upgrade failed ({exc}). Rolling back to {ws}:{old_tag} ...", file=sys.stderr)
        _set_webserver_in_yaml(cfg_path, ws, old_tag)
        rb_norm = normalize_project_config(load_yaml(cfg_path), adapter)
        rb_env = _sync_project_env(proj_path, adapter, rb_norm, ports)
        rb_profile = rb_env.get("COMPOSE_PROFILES") or None
        run_cmd(project_compose_cmd(proj_path, rb_profile, ["up", "-d", "--no-deps", "--force-recreate", ws]), cwd=proj_path, check=False)
        ok_rb, rb_code, _ = _probe_project_health(proj_path, adapter, ports)
        rb_state = f"healthy (HTTP {rb_code})" if ok_rb else f"unhealthy (code={rb_code})"
        print(f"[ROLLBACK] Restored {ws}:{old_tag} -> {rb_state}.", file=sys.stderr)
        return 1

    print(f"[OK] Upgraded '{args.name}' webserver {ws}: {old_tag} -> {target_tag} (PHP container untouched, secrets preserved).")
    return 0


_PHP_VER_RE = re.compile(r"^[0-9]+\.[0-9]+$")


def _set_php_version_in_yaml(cfg_path: Path, version: str) -> None:
    raw = load_yaml(cfg_path)
    php_blk = _get_php_block_mut(raw)
    php_blk["version"] = str(version)
    save_yaml_atomic(cfg_path, raw)


def _live_container_php_major_minor(proj_path: Path, profile: str | None, service: str) -> str:
    res = run_cmd(
        project_compose_cmd(proj_path, profile, ["exec", "-T", service, "php", "-r", "echo PHP_MAJOR_VERSION.'.'.PHP_MINOR_VERSION;"]),
        cwd=proj_path,
        capture=True,
        check=False,
    )
    if res.returncode != 0:
        return ""
    return res.stdout.strip()


def cmd_upgrade_php(args: Any, _healthcheck_fn: Any = None) -> int:
    entry, proj_path, adapter, norm = _require_registered(args.name)
    if norm.get("runtime_name") != "php":
        raise ValueError(f"Project '{args.name}' does not use a PHP runtime (runtime={norm.get('runtime_name')}).")

    target_ver = (getattr(args, "version", None) or "").strip()
    if not _PHP_VER_RE.fullmatch(target_ver):
        raise ValueError(f"Invalid PHP version '{target_ver}'. Expected format: 8.x (e.g., 8.3, 8.4, 8.5).")

    target_image = f"dockerlab/php:{target_ver}"
    if run_cmd(["docker", "image", "inspect", target_image], capture=True, check=False).returncode != 0:
        raise RuntimeError(
            f"Local image '{target_image}' is not installed (no automatic pull/build performed).\n"
            f"Build it with: {DOCKERLAB_ROOT / 'infrastructure' / 'php' / 'scripts' / 'build.sh'} {target_ver}"
        )

    old_ver = (norm.get("runtime_version") or "").strip()
    if old_ver == target_ver:
        print(f"[OK] Project '{args.name}' is already on PHP {target_ver} ({target_image}).")
        return 0

    # Pre-flight compatibility checks BEFORE touching dockerlab.yml or containers
    php_full, mods = _load_image_php_modules(target_image)
    issues: list[str] = []

    declared = [str(e) for e in (norm.get("runtime_extensions") or [])]
    missing_exts = [e for e in declared if e.lower() not in mods and not (e.lower() == "opcache" and "zend opcache" in mods)]
    if missing_exts:
        issues.append(f"Declared extension(s) missing in {target_image}: {', '.join(missing_exts)}")

    composer_issues = check_composer_compatibility(resolve_source_dir(proj_path, norm) / "composer.json", php_full, mods)
    issues.extend(composer_issues)

    force = bool(getattr(args, "force", False))
    if issues:
        if not force:
            detail = "\n  - ".join(issues)
            print(
                f"[ERROR] PHP upgrade {old_ver} -> {target_ver} blocked by compatibility check(s) (no live changes made):\n  - {detail}\n"
                f"Re-run with --force only if you intend to override these checks.",
                file=sys.stderr,
            )
            return 1
        print(f"[WARN] --force specified; proceeding despite compatibility warning(s):", file=sys.stderr)
        for iss in issues:
            print(f"  - {iss}", file=sys.stderr)
    else:
        print(f"[OK] Pre-flight compatibility passed for {target_image} (PHP {php_full}, {len(declared)} declared ext(s), composer.json checked).")

    cfg_path = proj_path / adapter.get("config_file", "dockerlab.yml")
    ports = dict(entry.get("ports") or {})
    rt_service = str((adapter.get("default_runtime") or {}).get("service") or "php")
    old_env = read_env_file(proj_path / ".env")
    old_profile = old_env.get("COMPOSE_PROFILES") or None

    try:
        _set_php_version_in_yaml(cfg_path, target_ver)
        new_norm = normalize_project_config(load_yaml(cfg_path), adapter)
        new_env = _sync_project_env(proj_path, adapter, new_norm, ports)
        new_profile = new_env.get("COMPOSE_PROFILES") or None

        php_svcs = list_php_compose_services(proj_path, new_profile) or [rt_service]
        # Recreate ONLY PHP-runtime services (keep webserver and vite running uninterrupted when possible)
        run_cmd(project_compose_cmd(proj_path, new_profile, ["up", "-d", "--no-deps", "--force-recreate", *php_svcs]), cwd=proj_path)

        live_mm = _live_container_php_major_minor(proj_path, new_profile, rt_service)
        if live_mm != target_ver:
            raise RuntimeError(f"Expected live PHP '{target_ver}' inside '{rt_service}', got '{live_mm or 'unknown'}'.")

        hc_fn = _healthcheck_fn or _probe_project_health
        ok_hc, code, msg = hc_fn(proj_path, adapter, ports)
        if not ok_hc:
            raise RuntimeError(f"Healthcheck failed after upgrading PHP to {target_ver} (code={code}, {msg}).")
    except Exception as exc:
        print(f"[ERROR] PHP upgrade failed ({exc}). Rolling back to PHP {old_ver} ...", file=sys.stderr)
        _set_php_version_in_yaml(cfg_path, old_ver)
        rb_norm = normalize_project_config(load_yaml(cfg_path), adapter)
        rb_env = _sync_project_env(proj_path, adapter, rb_norm, ports)
        rb_profile = rb_env.get("COMPOSE_PROFILES") or old_profile
        rb_svcs = list_php_compose_services(proj_path, rb_profile) or [rt_service]
        run_cmd(project_compose_cmd(proj_path, rb_profile, ["up", "-d", "--no-deps", "--force-recreate", *rb_svcs]), cwd=proj_path, check=False)
        rb_mm = _live_container_php_major_minor(proj_path, rb_profile, rt_service)
        ok_rb, rb_code, _ = _probe_project_health(proj_path, adapter, ports)
        rb_state = f"healthy (HTTP {rb_code}, PHP {rb_mm})" if ok_rb else f"unhealthy (code={rb_code}, PHP {rb_mm})"
        print(f"[ROLLBACK] Restored PHP {old_ver} -> {rb_state}.", file=sys.stderr)
        return 1

    print(f"[OK] Upgraded '{args.name}' PHP: {old_ver} -> {target_ver} (services recreated: {', '.join(php_svcs)}; secrets preserved).")
    return 0
