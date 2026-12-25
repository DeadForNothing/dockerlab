"""Stack-agnostic `dev adopt` workflow: detect, inspect, validate --spec, backup .env, import DB."""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

from .adapters import discover_adapters, get_adapter
from .config import (
    generate_secret,
    load_yaml,
    normalize_project_config,
    read_env_file,
    sanitize_sql_name,
    save_yaml_atomic,
    validate_project_name,
)
from .docker_ops import (
    create_project_db,
    create_project_pg_db,
    ensure_infra_for_project,
    ensure_shared_cache_volumes,
    local_db_status,
    project_compose_cmd,
    restore_database_file,
    run_cmd,
    wait_for_local_db_healthy,
)
from .image_policy import (
    db_volume_mount_path,
    default_image_for,
    local_db_volume_name,
    shared_db_default_tag,
    validate_tag,
)
from .php_compat import check_composer_compatibility
from .registry import allocate_free_port, check_port_available, get_project, upsert_project, utc_now

_GIT_URL_RE = re.compile(r"^(?:https?://|ssh://|file://|git@)", re.I)
_SAFE_TOKEN_BAD = ("/", ":", "@", "..", ";", "$", "`", "\\", " ", "\t", "\n", "\r")
_SAFE_PROFILE_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
_SAFE_PORT_KEY_RE = re.compile(r"^[a-z][a-z0-9_]{0,23}$")

_SPEC_ALLOWED_TOP = {
    "stack", "name", "runtime_version", "webserver", "database",
    "services", "profiles", "ports", "app_version",
}
_SPEC_ALLOWED_WS = {"type", "tag"}
_SPEC_ALLOWED_DB = {"engine", "version"}


def is_git_url(source: str) -> bool:
    return bool(_GIT_URL_RE.match((source or "").strip()))


def derive_project_name(source: str) -> str:
    raw = (source or "").strip().rstrip("/")
    if raw.startswith("git@") and ":" in raw:
        raw = raw.split(":", 1)[1]
    base = Path(raw).name
    if base.endswith(".git"):
        base = base[:-4]
    slug = re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")
    slug = re.sub(r"-+", "-", slug)[:48].strip("-")
    return slug or "adopted-app"


def _check_safe_scalar(val: str, field: str) -> str:
    s = str(val).strip()
    if not s:
        raise ValueError(f"Spec field '{field}' cannot be empty.")
    for bad in _SAFE_TOKEN_BAD:
        if bad in s:
            raise ValueError(f"Spec field '{field}' contains forbidden character(s) in '{s}'.")
    return s


def load_and_validate_spec(spec_path: Path) -> dict[str, Any]:
    """Strictly load and allowlist-validate an optional adopt spec YAML (zero code execution)."""
    if not spec_path.is_file():
        raise FileNotFoundError(f"Spec file not found: {spec_path}")
    try:
        raw = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(f"Invalid YAML in spec file '{spec_path}': {exc}") from exc
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ValueError(f"Spec file '{spec_path}' must contain a YAML mapping.")

    unknown = sorted(set(raw.keys()) - _SPEC_ALLOWED_TOP)
    if unknown:
        raise ValueError(
            f"Disallowed/unknown field(s) in spec '{spec_path}': {', '.join(unknown)}. "
            f"Allowed: {', '.join(sorted(_SPEC_ALLOWED_TOP))}"
        )

    out: dict[str, Any] = {}
    if "stack" in raw:
        out["stack"] = _check_safe_scalar(str(raw["stack"]), "stack").lower()
    if "name" in raw:
        nm = _check_safe_scalar(str(raw["name"]), "name")
        validate_project_name(nm)
        out["name"] = nm
    if "runtime_version" in raw:
        out["runtime_version"] = _check_safe_scalar(str(raw["runtime_version"]), "runtime_version")
    if "app_version" in raw:
        out["app_version"] = _check_safe_scalar(str(raw["app_version"]), "app_version")

    if "webserver" in raw:
        ws = raw["webserver"]
        if isinstance(ws, str):
            out["webserver"] = {"type": _check_safe_scalar(ws, "webserver").lower()}
        elif isinstance(ws, dict):
            bad_ws = sorted(set(ws.keys()) - _SPEC_ALLOWED_WS)
            if bad_ws:
                raise ValueError(f"Disallowed field(s) in spec webserver: {', '.join(bad_ws)}")
            ws_out: dict[str, str] = {}
            if "type" in ws:
                ws_out["type"] = _check_safe_scalar(str(ws["type"]), "webserver.type").lower()
            if "tag" in ws:
                ws_out["tag"] = _check_safe_scalar(str(ws["tag"]), "webserver.tag")
            out["webserver"] = ws_out
        else:
            raise ValueError("Spec field 'webserver' must be a string or mapping.")

    if "database" in raw:
        db = raw["database"]
        if isinstance(db, str):
            out["database"] = {"engine": _check_safe_scalar(db, "database").lower()}
        elif isinstance(db, dict):
            bad_db = sorted(set(db.keys()) - _SPEC_ALLOWED_DB)
            if bad_db:
                raise ValueError(f"Disallowed field(s) in spec database: {', '.join(bad_db)}")
            db_out: dict[str, str] = {}
            if "engine" in db:
                db_out["engine"] = _check_safe_scalar(str(db["engine"]), "database.engine").lower()
            if "version" in db:
                db_out["version"] = _check_safe_scalar(str(db["version"]), "database.version")
            out["database"] = db_out
        else:
            raise ValueError("Spec field 'database' must be a string or mapping.")

    if "services" in raw:
        svcs = raw["services"]
        if not isinstance(svcs, dict):
            raise ValueError("Spec field 'services' must be a mapping.")
        bad_svcs = sorted(set(svcs.keys()) - {"redis"})
        if bad_svcs:
            raise ValueError(f"Disallowed field(s) in spec services: {', '.join(bad_svcs)} (only 'redis' allowed)")
        if "redis" in svcs:
            rd = svcs["redis"]
            if not isinstance(rd, dict) or set(rd.keys()) - {"enabled"} or not isinstance(rd.get("enabled"), bool):
                raise ValueError("Spec field 'services.redis' may only contain boolean 'enabled'.")
            out["services"] = {"redis": {"enabled": bool(rd["enabled"])}}

    if "profiles" in raw:
        profs = raw["profiles"]
        if not isinstance(profs, list):
            raise ValueError("Spec field 'profiles' must be a list.")
        cleaned: list[str] = []
        for p in profs:
            ps = _check_safe_scalar(str(p), "profiles[]").lower()
            if not _SAFE_PROFILE_RE.fullmatch(ps):
                raise ValueError(f"Invalid profile name '{ps}' in spec.")
            if ps not in cleaned:
                cleaned.append(ps)
        out["profiles"] = cleaned

    if "ports" in raw:
        pm = raw["ports"]
        if not isinstance(pm, dict):
            raise ValueError("Spec field 'ports' must be a mapping.")
        p_out: dict[str, int] = {}
        for k, v in pm.items():
            ks = str(k).strip().lower()
            if not _SAFE_PORT_KEY_RE.fullmatch(ks):
                raise ValueError(f"Invalid port key '{k}' in spec.")
            if not isinstance(v, int) or isinstance(v, bool) or not (1024 <= v <= 65535):
                raise ValueError(f"Invalid port value '{v}' for '{ks}' in spec (must be integer 1024-65535).")
            p_out[ks] = v
        out["ports"] = p_out

    return out


def detect_stack(src_dir: Path, adapters: dict[str, dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Data-driven stack detection using `detect` blocks in templates/*/adapter.json."""
    adps = adapters if adapters is not None else discover_adapters()
    matches: list[dict[str, Any]] = []
    for stack, meta in adps.items():
        det = meta.get("detect")
        if not isinstance(det, dict):
            continue
        all_of = [str(x) for x in (det.get("all_of") or [])]
        any_of = [str(x) for x in (det.get("any_of") or [])]
        file_contains = det.get("file_contains") or {}
        if not all_of and not any_of and not file_contains:
            continue

        reasons: list[str] = []
        ok = True
        for rel in all_of:
            if (src_dir / rel).exists():
                reasons.append(f"has {rel}")
            else:
                ok = False
                break
        if not ok:
            continue

        if any_of:
            hit_any = [rel for rel in any_of if (src_dir / rel).exists()]
            if not hit_any:
                continue
            reasons.append(f"has {'/'.join(hit_any)}")

        if isinstance(file_contains, dict):
            for rel, needles in file_contains.items():
                fp = src_dir / rel
                if not fp.is_file():
                    ok = False
                    break
                text = fp.read_text(encoding="utf-8", errors="ignore")
                for needle in needles:
                    if str(needle) not in text:
                        ok = False
                        break
                    reasons.append(f"{rel} contains '{needle}'")
                if not ok:
                    break
        if not ok:
            continue

        matches.append({
            "stack": stack,
            "weight": int(det.get("weight") or 50),
            "reasons": reasons,
        })
    matches.sort(key=lambda m: (-m["weight"], m["stack"]))
    return matches


def run_inspect_hook(adapter: dict[str, Any], src_dir: Path) -> dict[str, Any]:
    """Run read-only adapter `inspect` hook and parse JSON stdout (never fails fatally)."""
    hooks = adapter.get("hooks") or {}
    cmd_spec = hooks.get("inspect")
    if not cmd_spec:
        return {}
    adapter_dir = Path(adapter["_dir"])
    parts = shlex.split(cmd_spec)
    script = adapter_dir / parts[0]
    if not script.is_file():
        return {}
    env = os.environ.copy()
    env["DL_STACK"] = str(adapter["stack"])
    env["DL_SOURCE_DIR"] = str(src_dir)
    env["DL_PROJECT_PATH"] = str(src_dir.parent)
    res = subprocess.run(
        [str(script), *parts[1:]],
        cwd=str(src_dir),
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if res.returncode != 0 or not res.stdout.strip():
        return {}
    try:
        data = json.loads(res.stdout)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _probe_local_php_images(supported_versions: list[str]) -> dict[str, tuple[str, set[str]]]:
    from .commands import _load_image_php_modules
    out: dict[str, tuple[str, set[str]]] = {}
    for ver in supported_versions:
        img = f"dockerlab/php:{ver}"
        if run_cmd(["docker", "image", "inspect", img], capture=True, check=False).returncode == 0:
            try:
                out[ver] = _load_image_php_modules(img)
            except Exception:
                continue
    return out


def backup_adopted_env(src_dir: Path, proj_path: Path) -> Path | None:
    """Create a mode-0600 backup of <src_dir>/.env before the first sync."""
    src_env = src_dir / ".env"
    if not src_env.is_file():
        return None
    bdir = proj_path / ".dockerlab"
    bdir.mkdir(parents=True, exist_ok=True)
    ts = utc_now().replace(":", "").replace("-", "").replace("+0000", "Z")
    dest = bdir / f"adopted-env-backup-{ts}.env"
    raw = src_env.read_bytes()
    fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as fh:
        fh.write(raw)
    os.chmod(dest, 0o600)
    return dest


def _find_embedded_spec(src_dir: Path) -> Path | None:
    for fname in ("dockerlab.yml", ".dockerlab.yml"):
        cand = src_dir / fname
        if cand.is_file():
            return cand
    return None


def _parse_extra_ports(items: list[str] | None) -> dict[str, int]:
    out: dict[str, int] = {}
    for item in items or []:
        if "=" not in item:
            raise ValueError(f"Invalid --extra-port '{item}'. Expected format: name=port")
        k, v = item.split("=", 1)
        k = k.strip().lower()
        if not k or not v.strip().isdigit():
            raise ValueError(f"Invalid --extra-port '{item}'. Expected format: name=port")
        out[k] = int(v.strip())
    return out


def _prompt_confirm(summary: str) -> bool:
    print(summary)
    try:
        ans = input("Proceed with adopting this project? [y/N]: ").strip().lower()
    except EOFError:
        return False
    return ans in ("y", "yes")


def cmd_adopt(args: Any) -> int:
    from .commands import _copy_template, _pull_if_missing, _start_project, _sync_project_env, _update_yaml_metadata

    source_raw = (args.source or "").strip()
    if not source_raw:
        raise ValueError("Source path or Git URL is required.")
    git_src = is_git_url(source_raw)

    if args.copy and args.move:
        raise ValueError("Cannot use --copy and --move together.")
    if git_src and (args.copy or args.move):
        raise ValueError("Cannot use --copy or --move with a Git repository URL.")

    import_db_raw = (getattr(args, "import_db", None) or "").strip()
    import_db_path: Path | None = None
    if import_db_raw:
        import_db_path = Path(import_db_raw).expanduser().resolve()
        if not import_db_path.is_file():
            raise FileNotFoundError(f"Database dump file not found: {import_db_path}")
        if not (import_db_path.name.endswith(".sql") or import_db_path.name.endswith(".sql.gz")):
            raise ValueError(f"--import-db must point to a .sql or .sql.gz file (got: {import_db_path.name}).")

    # Determine explicit spec file (if passed via --spec)
    explicit_spec: dict[str, Any] = {}
    spec_source_label: str | None = None
    if args.spec:
        sp = Path(args.spec).expanduser().resolve()
        explicit_spec = load_and_validate_spec(sp)
        spec_source_label = str(sp)

    # For local sources, inspect BEFORE creating wrapper or touching disk
    src_local: Path | None = None
    if not git_src:
        src_local = Path(source_raw).expanduser().resolve()
        if not src_local.is_dir():
            raise FileNotFoundError(f"Source directory not found: {src_local}")
        if not explicit_spec:
            emb = _find_embedded_spec(src_local)
            if emb:
                explicit_spec = load_and_validate_spec(emb)
                spec_source_label = str(emb)

    # Early non-interactive guard (before cloning or writing anything)
    if not args.dry_run and not args.yes and not sys.stdin.isatty():
        raise ValueError("Non-interactive stdin detected. Re-run with --yes to confirm or --dry-run to preview.")

    # Dry-run on a Git URL without cloning
    adapters = discover_adapters()
    if git_src and args.dry_run:
        stack_guess = args.stack or explicit_spec.get("stack")
        if not stack_guess:
            print(json.dumps({
                "dry_run": True,
                "source": source_raw,
                "source_type": "git",
                "branch": args.branch,
                "note": "Git repositories are not cloned during --dry-run. Pass --stack <stack> or --spec <file> to preview full plan.",
            }, indent=2))
            return 0
        adapter = get_adapter(stack_guess)
        name = args.name or explicit_spec.get("name") or derive_project_name(source_raw)
        validate_project_name(name)
        if get_project(name):
            raise ValueError(f"Project '{name}' already exists in registry.")
        plan = {
            "dry_run": True,
            "source": source_raw,
            "source_type": "git",
            "branch": args.branch,
            "name": name,
            "stack": stack_guess,
            "wrapper_dir": str(Path(args.dir).expanduser().resolve() if args.dir else (Path(adapter.get("projects_dir", f"~/Projects/{stack_guess}")).expanduser() / name)),
        }
        print(json.dumps(plan, indent=2))
        return 0

    # If Git source, clone into wrapper/src first (using `--` to prevent flag injection)
    cloned_wrapper: Path | None = None
    if git_src:
        pre_name = args.name or explicit_spec.get("name") or derive_project_name(source_raw)
        validate_project_name(pre_name)
        if get_project(pre_name):
            raise ValueError(f"Project '{pre_name}' already exists in registry.")
        pre_stack = args.stack or explicit_spec.get("stack")
        default_parent = (
            Path(get_adapter(pre_stack).get("projects_dir", f"~/Projects/{pre_stack}")).expanduser()
            if pre_stack and pre_stack in adapters
            else Path("~/Projects/adopted").expanduser()
        )
        wrapper_path = Path(args.dir).expanduser().resolve() if args.dir else (default_parent / pre_name)
        if wrapper_path.exists() and any(wrapper_path.iterdir()):
            raise ValueError(f"Destination directory already exists and is not empty: {wrapper_path}")
        wrapper_path.mkdir(parents=True, exist_ok=True)
        clone_dest = wrapper_path / "src"
        clone_cmd = ["git", "clone"]
        if args.branch:
            clone_cmd.extend(["--branch", str(args.branch)])
        clone_cmd.extend(["--", source_raw, str(clone_dest)])
        try:
            run_cmd(clone_cmd, capture=False, check=True)
        except Exception:
            shutil.rmtree(wrapper_path, ignore_errors=True)
            raise
        cloned_wrapper = wrapper_path
        src_local = clone_dest
        # Check embedded dockerlab.yml / .dockerlab.yml inside freshly cloned repo
        if not explicit_spec:
            emb = _find_embedded_spec(src_local)
            if emb:
                try:
                    explicit_spec = load_and_validate_spec(emb)
                    spec_source_label = str(emb)
                except Exception:
                    shutil.rmtree(wrapper_path, ignore_errors=True)
                    raise

    assert src_local is not None

    # Detect stack if neither --stack nor spec specified it
    matches = detect_stack(src_local, adapters=adapters)
    chosen_stack = (args.stack or explicit_spec.get("stack") or (matches[0]["stack"] if matches else "")).strip().lower()
    if not chosen_stack:
        if cloned_wrapper:
            shutil.rmtree(cloned_wrapper, ignore_errors=True)
        raise ValueError(
            f"Could not detect stack for '{src_local}'. Pass --stack <stack> explicitly. "
            f"Available: {', '.join(sorted(adapters))}"
        )
    try:
        adapter = get_adapter(chosen_stack)
    except Exception:
        if cloned_wrapper:
            shutil.rmtree(cloned_wrapper, ignore_errors=True)
        raise

    # Run read-only adapter inspect hook
    insp = run_inspect_hook(adapter, src_local)
    warnings: list[str] = list(insp.get("warnings") or [])
    notes: list[str] = list(insp.get("notes") or [])
    if spec_source_label:
        notes.insert(0, f"Loaded spec file: {spec_source_label}")

    # Resolve project name & wrapper path
    name = args.name or explicit_spec.get("name") or derive_project_name(source_raw)
    try:
        validate_project_name(name)
        if get_project(name):
            raise ValueError(f"Project '{name}' already exists in registry.")
    except Exception:
        if cloned_wrapper:
            shutil.rmtree(cloned_wrapper, ignore_errors=True)
        raise

    if cloned_wrapper:
        proj_path = cloned_wrapper
    else:
        base_dir = Path(adapter.get("projects_dir", f"~/Projects/{chosen_stack}")).expanduser()
        proj_path = Path(args.dir).expanduser().resolve() if args.dir else (base_dir / name)
        if proj_path.exists() and any(proj_path.iterdir()):
            raise ValueError(f"Destination directory already exists and is not empty: {proj_path}")

    # Resolve runtime version & check PHP composer.json compatibility if applicable
    default_rt = adapter.get("default_runtime") or {}
    rt_name = default_rt.get("name")
    supported_vers = [str(v) for v in (default_rt.get("supported_versions") or [])]
    rt_ver = str(args.runtime_version or explicit_spec.get("runtime_version") or default_rt.get("version") or "")
    compat_versions: list[str] = []
    if rt_name == "php" and (src_local / "composer.json").is_file():
        local_phps = _probe_local_php_images(supported_vers)
        for ver, (php_full, mods) in local_phps.items():
            ci = check_composer_compatibility(src_local / "composer.json", php_full, mods)
            if not ci:
                compat_versions.append(ver)
        if not args.runtime_version and not explicit_spec.get("runtime_version") and compat_versions:
            if rt_ver not in compat_versions:
                rt_ver = compat_versions[-1]
        if rt_ver in local_phps:
            sel_full, sel_mods = local_phps[rt_ver]
            sel_issues = check_composer_compatibility(src_local / "composer.json", sel_full, sel_mods)
            warnings.extend(sel_issues)
        if compat_versions:
            notes.append(f"Compatible local dockerlab/php version(s): {', '.join(compat_versions)}")
        elif local_phps:
            warnings.append(f"No installed dockerlab/php image satisfied composer.json constraints (checked: {', '.join(sorted(local_phps))}).")

    if rt_ver and supported_vers and rt_ver not in supported_vers:
        if cloned_wrapper:
            shutil.rmtree(cloned_wrapper, ignore_errors=True)
        raise ValueError(f"Unsupported {rt_name} version '{rt_ver}' for stack '{chosen_stack}'. Supported: {', '.join(supported_vers)}")

    # Resolve webserver & tag (CLI > spec > default)
    spec_ws = explicit_spec.get("webserver") if isinstance(explicit_spec.get("webserver"), dict) else {}
    allowed_ws = [str(w).lower() for w in (adapter.get("allowed_webservers") or ["none"])]
    ws = str(args.web or spec_ws.get("type") or adapter.get("default_webserver", "none")).strip().lower()
    if ws not in allowed_ws:
        if cloned_wrapper:
            shutil.rmtree(cloned_wrapper, ignore_errors=True)
        raise ValueError(f"Unsupported webserver '{ws}' for stack '{chosen_stack}'. Allowed: {', '.join(allowed_ws)}")

    web_tag = (getattr(args, "web_tag", None) or spec_ws.get("tag") or "").strip()
    if web_tag:
        if ws == "none":
            if cloned_wrapper:
                shutil.rmtree(cloned_wrapper, ignore_errors=True)
            raise ValueError(f"Stack '{chosen_stack}' uses webserver=none; web tag is not supported.")
        validate_tag(ws, web_tag)
    elif ws in ("nginx", "apache"):
        web_tag, _ = default_image_for(ws)

    # Resolve database engine, mode, version (CLI > spec > inspect suggestion > adapter default)
    spec_db = explicit_spec.get("database") if isinstance(explicit_spec.get("database"), dict) else {}
    default_db = str(adapter.get("default_database") or "mariadb").lower()
    allowed_dbs = [str(x).lower() for x in (adapter.get("allowed_databases") or [default_db])]
    db_engine = str(args.db or spec_db.get("engine") or insp.get("suggested_db") or default_db).strip().lower()
    if db_engine not in allowed_dbs:
        if cloned_wrapper:
            shutil.rmtree(cloned_wrapper, ignore_errors=True)
        raise ValueError(f"Unsupported database '{db_engine}' for stack '{chosen_stack}'. Allowed: {', '.join(allowed_dbs)}")

    if import_db_path and db_engine == "none":
        if cloned_wrapper:
            shutil.rmtree(cloned_wrapper, ignore_errors=True)
        raise ValueError("Cannot use --import-db when database engine is 'none'.")

    db_ver_req = (getattr(args, "db_version", None) or spec_db.get("version") or "").strip()
    if db_engine == "none":
        if db_ver_req:
            if cloned_wrapper:
                shutil.rmtree(cloned_wrapper, ignore_errors=True)
            raise ValueError("Cannot specify database version when database engine is 'none'.")
        db_mode = "none"
        db_version = ""
    else:
        shared_tag = shared_db_default_tag(db_engine)
        if not db_ver_req or db_ver_req == shared_tag:
            db_mode = "shared"
            db_version = shared_tag
        else:
            validate_tag(db_engine, db_ver_req)
            db_mode = "local"
            db_version = db_ver_req

    # Resolve redis & optional profiles
    spec_redis = ((explicit_spec.get("services") or {}).get("redis") or {}).get("enabled")
    adapter_redis_def = bool((adapter.get("services") or {}).get("redis", {}).get("enabled_default", False))
    if isinstance(spec_redis, bool):
        redis_enabled = spec_redis
    elif insp.get("suggested_redis"):
        redis_enabled = True
    else:
        redis_enabled = adapter_redis_def

    profiles: list[str] = []
    for p in [*(explicit_spec.get("profiles") or []), *(args.profile or [])]:
        ps = str(p).strip().lower()
        if ps and ps not in profiles:
            profiles.append(ps)
    suggested_profiles = [str(p) for p in (insp.get("suggested_profiles") or []) if p not in profiles]

    # Allocate ports (CLI > spec > auto-allocate)
    spec_ports = explicit_spec.get("ports") if isinstance(explicit_spec.get("ports"), dict) else {}
    extra_requested = _parse_extra_ports(args.extra_port)
    ports: dict[str, int] = {}
    chosen_ports: set[int] = set()
    for pdef in adapter.get("ports") or []:
        pname = pdef["name"]
        req_p = None
        if pdef.get("primary") and args.port:
            req_p = args.port
        elif pname in extra_requested:
            req_p = extra_requested[pname]
        elif pname in spec_ports:
            req_p = int(spec_ports[pname])
        if req_p is not None:
            ok, reason = check_port_available(req_p)
            if not ok:
                if cloned_wrapper:
                    shutil.rmtree(cloned_wrapper, ignore_errors=True)
                raise ValueError(f"Requested port {req_p} ({pname}) unavailable: {reason}")
            ports[pname] = req_p
        else:
            ports[pname] = allocate_free_port(int(pdef["default"]), already_chosen=chosen_ports)
        chosen_ports.add(ports[pname])

    source_mode = "git-clone" if git_src else ("copy" if args.copy else ("move" if args.move else "in-place"))
    effective_source_dir_label = str(src_local) if source_mode == "in-place" else str(proj_path / "src")

    plan: dict[str, Any] = {
        "dry_run": bool(args.dry_run),
        "name": name,
        "stack": chosen_stack,
        "detected_matches": matches,
        "source_mode": source_mode,
        "source_dir": effective_source_dir_label,
        "wrapper_dir": str(proj_path),
        "runtime": f"{rt_name}:{rt_ver}" if rt_name else "none",
        "webserver": ws,
        "web_tag": web_tag or None,
        "database": db_engine,
        "db_mode": db_mode,
        "db_version": db_version or None,
        "redis_enabled": redis_enabled,
        "profiles": profiles,
        "suggested_profiles": suggested_profiles,
        "ports": ports,
        "import_db": str(import_db_path) if import_db_path else None,
        "env_sync": not bool(args.no_env_sync),
        "install_deps": bool(args.install_deps),
        "notes": notes,
        "warnings": warnings,
    }
    if db_mode == "local":
        plan["local_db_volume"] = local_db_volume_name(name)
        plan["local_db_mount_path"] = db_volume_mount_path(db_engine, db_version)

    if args.dry_run:
        print(json.dumps(plan, indent=2, ensure_ascii=False))
        return 0

    # Interactive confirmation unless --yes
    if not args.yes:
        summary = (
            f"\nAdopt plan for '{name}' ({chosen_stack}):\n"
            f"  Source mode: {source_mode} ({effective_source_dir_label})\n"
            f"  Wrapper dir: {proj_path}\n"
            f"  Runtime:     {plan['runtime']} | Web: {ws}{(':' + web_tag) if web_tag else ''}\n"
            f"  Database:    {db_engine} ({db_mode}{(':' + db_version) if db_version else ''}) | Redis: {redis_enabled}\n"
            f"  Profiles:    {', '.join(profiles) or '(none)'} | Ports: {ports}\n"
            f"  Env sync:    {plan['env_sync']} | Install deps: {plan['install_deps']} | Import DB: {plan['import_db'] or 'no'}\n"
        )
        if warnings:
            summary += "  Warnings:\n" + "\n".join(f"    - {w}" for w in warnings) + "\n"
        if not _prompt_confirm(summary):
            if cloned_wrapper:
                shutil.rmtree(cloned_wrapper, ignore_errors=True)
            print("[CANCELLED] Adoption aborted by user (no changes made).")
            return 1

    # Prepare wrapper directory (skip overwriting cloned ./src)
    _copy_template(adapter, proj_path)
    final_src_dir: Path
    if git_src:
        final_src_dir = proj_path / "src"
    elif args.copy:
        final_src_dir = proj_path / "src"
        if final_src_dir.exists():
            shutil.rmtree(final_src_dir)
        shutil.copytree(src_local, final_src_dir, symlinks=True)
    elif args.move:
        final_src_dir = proj_path / "src"
        if final_src_dir.exists():
            shutil.rmtree(final_src_dir)
        shutil.move(str(src_local), str(final_src_dir))
    else:
        final_src_dir = src_local

    # Write dockerlab.yml (record `source_dir` ONLY when using external in-place source)
    cfg_path = proj_path / adapter.get("config_file", "dockerlab.yml")
    _update_yaml_metadata(
        cfg_path, name, chosen_stack, rt_name, rt_ver, ws, ports,
        db_engine=db_engine, db_mode=db_mode, db_version=db_version,
    )
    raw_cfg = load_yaml(cfg_path)
    if source_mode == "in-place":
        raw_cfg["source_dir"] = str(final_src_dir)
    else:
        raw_cfg.pop("source_dir", None)
    if web_tag and ws in ("nginx", "apache"):
        raw_cfg["webserver"] = {"type": ws, "tag": web_tag}
    raw_cfg["profiles"] = profiles
    raw_cfg.setdefault("services", {})
    r_blk = raw_cfg["services"].get("redis") if isinstance(raw_cfg["services"].get("redis"), dict) else {}
    r_blk["enabled"] = redis_enabled
    r_blk.setdefault("mode", "shared")
    raw_cfg["services"]["redis"] = r_blk
    if explicit_spec.get("app_version"):
        raw_cfg["app_version"] = explicit_spec["app_version"]
    save_yaml_atomic(cfg_path, raw_cfg)
    norm = normalize_project_config(raw_cfg, adapter)

    # Backup original <source>/.env (mode 0600) BEFORE first sync
    if not args.no_env_sync:
        bkp = backup_adopted_env(final_src_dir, proj_path)
        if bkp:
            print(f"[OK] Backed up source .env to {bkp} (mode 0600).")

    # Ensure ONLY required shared infra services are up
    needs_mdb = (db_engine == "mariadb" and db_mode == "shared")
    needs_pg = (db_engine == "postgres" and db_mode == "shared")
    ensure_infra_for_project(
        needs_mariadb=needs_mdb,
        needs_redis=redis_enabled,
        needs_postgres=needs_pg,
        tools=bool(args.tools),
    )
    ensure_shared_cache_volumes(adapter, os.getuid(), os.getgid())

    db_name = sanitize_sql_name(name, "_db") if db_engine != "none" else None
    db_user = sanitize_sql_name(name, "_user") if db_engine != "none" else None
    db_pass = generate_secret(28) if db_engine != "none" else None
    if needs_mdb and db_name and db_user and db_pass:
        create_project_db(db_name, db_user, db_pass)
        print(f"[OK] Created isolated MariaDB database '{db_name}' and user '{db_user}'.")
    elif needs_pg and db_name and db_user and db_pass:
        create_project_pg_db(db_name, db_user, db_pass)
        print(f"[OK] Created isolated PostgreSQL database '{db_name}' and role '{db_user}'.")
    elif db_mode == "local":
        _pull_if_missing(validate_tag(db_engine, db_version))
        print(f"[OK] Configured per-project local {db_engine}:{db_version} (volume={local_db_volume_name(name)}).")

    env = _sync_project_env(
        proj_path, adapter, norm, ports,
        db_name=db_name, db_user=db_user, db_password=db_pass,
        skip_app_env_sync=bool(args.no_env_sync),
    )
    print(f"[OK] Wrote {proj_path / '.env'} (mode 0600, secrets redacted).")

    # Optional explicit DB dump import
    if import_db_path and db_name:
        local_cname: str | None = None
        if db_mode == "local":
            compose_project = env.get("COMPOSE_PROJECT_NAME") or (name if name.startswith("dl-") else f"dl-{name}")
            st_loc = local_db_status(compose_project)
            if st_loc["health"] != "healthy":
                run_cmd(project_compose_cmd(proj_path, env.get("COMPOSE_PROFILES") or None, ["up", "-d", "db"]), cwd=proj_path)
                local_cname = wait_for_local_db_healthy(compose_project, wait_seconds=60)
            else:
                local_cname = st_loc["container"]
        restore_database_file(
            db_name, import_db_path,
            db_engine=db_engine,
            db_mode=db_mode,
            container_name=local_cname,
            db_user=env.get("DB_USER") or None,
            db_password=env.get("DB_PASSWORD") or None,
            db_root_password=env.get("DB_ROOT_PASSWORD") or None,
        )
        print(f"[OK] Imported {db_engine} ({db_mode}) dump from {import_db_path} into '{db_name}'.")

    # Optional dependency installation (ONLY when explicitly requested)
    if args.install_deps:
        if (adapter.get("hooks") or {}).get("install_deps"):
            from .adapters import run_adapter_hook
            run_adapter_hook(
                adapter, "install_deps", proj_path,
                extra_env={
                    "DL_PROJECT_NAME": name,
                    "DL_SOURCE_DIR": str(final_src_dir),
                    "DL_HOST_UID": str(os.getuid()),
                    "DL_HOST_GID": str(os.getgid()),
                },
                check=True,
            )
            print("[OK] Installed dependencies via adapter hook.")
        else:
            print(f"[INFO] Stack '{chosen_stack}' has no install_deps hook; skipping.")

    now = utc_now()
    entry = {
        "name": name,
        "stack": chosen_stack,
        "path": str(proj_path),
        "ports": ports,
        "state": "configured",
        "created_at": now,
        "last_started_at": None,
        "archived_at": None,
    }
    upsert_project(entry)
    print(f"[OK] Adopted '{name}' ({chosen_stack}, {source_mode}) -> wrapper={proj_path}, source={final_src_dir}.")

    if warnings:
        for w in warnings:
            print(f"[WARN] {w}", file=sys.stderr)
    if suggested_profiles:
        print(f"[HINT] Consider enabling profile(s): {', '.join(suggested_profiles)} (edit profiles in dockerlab.yml, then `dev restart {name}`).")

    if not args.no_start and (proj_path / "compose.yml").is_file():
        return _start_project(name, tools=bool(args.tools), skip_app_env_sync=bool(args.no_env_sync))
    return 0
