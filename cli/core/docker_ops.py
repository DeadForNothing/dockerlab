"""Safe Docker, Compose, shared-infra, DB dump/restore, and proxy-free localhost HTTP checks."""

from __future__ import annotations

import gzip
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from .config import (
    ALL_EDGE_NETWORK_PREFIXES,
    ALL_VOLUME_PREFIXES,
    CREATE_DB_SCRIPT,
    CREATE_PG_DB_SCRIPT,
    DOCKERLAB_ROOT,
    INFRA_COMPOSE,
    INFRA_ENV,
    read_env_file,
    validate_sql_identifier,
)

INFRA_CONTAINER_NAMES = {"dockerlab-mariadb", "dockerlab-redis", "dockerlab-phpmyadmin", "dockerlab-postgres"}
PROTECTED_VOLUMES = {
    "dockerlab_mariadb_data",
    "dockerlab_postgres_data",
    "dockerlab_redis_data",
    "dockerlab_go_mod_cache",
    "dockerlab_go_build_cache",
    "dockerlab_cargo_cache",
}


def _no_proxy_opener() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_get_localhost(url: str, timeout: float = 5.0) -> tuple[int | None, str]:
    opener = _no_proxy_opener()
    req = urllib.request.Request(url, method="GET")
    try:
        with opener.open(req, timeout=timeout) as resp:
            return int(resp.status), "ok"
    except urllib.error.HTTPError as e:
        return int(e.code), f"http_{e.code}"
    except Exception as e:
        return None, str(e)


def wait_for_http(url: str, expected_codes: list[int], retries: int = 25, delay: float = 0.5) -> tuple[bool, int | None, str]:
    last_code: int | None = None
    last_msg = ""
    for _ in range(retries):
        code, msg = http_get_localhost(url, timeout=3.0)
        last_code, last_msg = code, msg
        if code is not None and code in expected_codes:
            return True, code, msg
        time.sleep(delay)
    return False, last_code, last_msg


def run_cmd(cmd: list[str], cwd: Path | None = None, capture: bool = False, check: bool = True) -> subprocess.CompletedProcess[str]:
    res = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
        check=False,
    )
    if check and res.returncode != 0:
        detail = (res.stderr or res.stdout or "").strip()
        raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(cmd)}" + (f"\n{detail}" if detail else ""))
    return res


def infra_compose_cmd(args: list[str]) -> list[str]:
    return ["docker", "compose", "-f", str(INFRA_COMPOSE), "--env-file", str(INFRA_ENV), *args]


def infra_status() -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for cname in sorted(INFRA_CONTAINER_NAMES):
        res = run_cmd(
            ["docker", "inspect", "-f", "{{.State.Status}}|{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}", cname],
            capture=True,
            check=False,
        )
        if res.returncode != 0:
            out[cname] = {"status": "absent", "health": "none"}
        else:
            st, hl = res.stdout.strip().split("|", 1)
            out[cname] = {"status": st, "health": hl}
    return out


def _ensure_services_network() -> None:
    if run_cmd(["docker", "network", "inspect", "dockerlab-services"], capture=True, check=False).returncode != 0:
        run_cmd([
            "docker", "network", "create", "--driver", "bridge",
            "--label", "com.dockerlab.managed=true",
            "--label", "com.dockerlab.role=shared-services",
            "dockerlab-services",
        ])


def ensure_redis_up(wait_seconds: int = 30) -> dict[str, dict[str, str]]:
    """Start ONLY the shared redis service (NEVER recreate mariadb/phpmyadmin/postgres)."""
    _ensure_services_network()
    st_now = infra_status()
    if st_now["dockerlab-redis"]["health"] == "healthy":
        return st_now
    run_cmd(infra_compose_cmd(["up", "-d", "redis"]))
    deadline = time.time() + wait_seconds
    while time.time() < deadline:
        st = infra_status()
        if st["dockerlab-redis"]["health"] == "healthy":
            return st
        time.sleep(1)
    raise RuntimeError("Redis service (dockerlab-redis) did not become healthy in time.")


def ensure_postgres_up(wait_seconds: int = 45) -> dict[str, dict[str, str]]:
    """Start ONLY the optional postgres service (NEVER recreate mariadb/redis/phpmyadmin)."""
    _ensure_services_network()
    st_now = infra_status()
    if st_now["dockerlab-postgres"]["health"] == "healthy":
        return st_now
    run_cmd(infra_compose_cmd(["--profile", "postgres", "up", "-d", "postgres"]))
    deadline = time.time() + wait_seconds
    while time.time() < deadline:
        st = infra_status()
        if st["dockerlab-postgres"]["health"] == "healthy":
            return st
        time.sleep(1)
    raise RuntimeError("PostgreSQL service (dockerlab-postgres) did not become healthy in time.")


def ensure_infra_up(tools: bool = False, postgres: bool = False, wait_seconds: int = 45) -> dict[str, dict[str, str]]:
    _ensure_services_network()
    args: list[str] = []
    if tools:
        args.extend(["--profile", "tools"])
    if postgres:
        args.extend(["--profile", "postgres"])
    args.extend(["up", "-d"])
    run_cmd(infra_compose_cmd(args))
    deadline = time.time() + wait_seconds
    while time.time() < deadline:
        st = infra_status()
        mdb_ok = st["dockerlab-mariadb"]["health"] == "healthy"
        rds_ok = st["dockerlab-redis"]["health"] == "healthy"
        pma_ok = (not tools) or st["dockerlab-phpmyadmin"]["status"] == "running"
        pg_ok = (not postgres) or st["dockerlab-postgres"]["health"] == "healthy"
        if mdb_ok and rds_ok and pma_ok and pg_ok:
            return st
        time.sleep(1)
    raise RuntimeError("Shared infrastructure services did not become healthy in time.")


def ensure_infra_for_project(
    *,
    needs_mariadb: bool = False,
    needs_redis: bool = False,
    needs_postgres: bool = False,
    tools: bool = False,
) -> None:
    """Start ONLY missing/unhealthy required services without recreating already-healthy containers."""
    if not (needs_mariadb or needs_redis or needs_postgres or tools):
        return
    st = infra_status()
    if needs_mariadb or needs_redis or tools:
        mdb_ok = (not needs_mariadb) or st["dockerlab-mariadb"]["health"] == "healthy"
        rds_ok = (not needs_redis) or st["dockerlab-redis"]["health"] == "healthy"
        pma_ok = (not tools) or st["dockerlab-phpmyadmin"]["status"] == "running"
        if not (mdb_ok and rds_ok and pma_ok):
            ensure_infra_up(tools=tools, postgres=False)
    if needs_postgres:
        ensure_postgres_up()


def ensure_shared_cache_volumes(adapter: dict[str, Any], uid: int, gid: int) -> None:
    """Create adapter-declared shared cache volumes (NEVER DB/Redis volumes) and align UID:GID ownership."""
    vols = adapter.get("shared_cache_volumes") or []
    if not vols:
        return
    for vdef in vols:
        vname = str(vdef.get("name") or "").strip()
        mount = str(vdef.get("mount") or "").strip()
        image = str(vdef.get("image") or "").strip()
        comp = str(vdef.get("component") or "shared-cache").strip()
        if not vname or not mount or not image:
            continue
        if vname in {"dockerlab_mariadb_data", "dockerlab_redis_data", "dockerlab_postgres_data"}:
            raise ValueError(f"Refusing to modify ownership of persistent DB/cache volume '{vname}'.")
        exists = run_cmd(["docker", "volume", "inspect", vname], capture=True, check=False).returncode == 0
        if not exists:
            run_cmd([
                "docker", "volume", "create",
                "--label", "com.dockerlab.managed=true",
                "--label", f"com.dockerlab.component={comp}",
                vname,
            ], capture=True, check=True)
        # Inspect ownership inside the volume using the stack's own image (no host sudo)
        check_script = (
            f'mkdir -p "{mount}" && '
            f'owner=$(stat -c "%u:%g" "{mount}") && '
            f'if [ "$owner" != "{uid}:{gid}" ]; then chown -R "{uid}:{gid}" "{mount}" && echo CHOWNED; fi'
        )
        run_cmd(
            ["docker", "run", "--rm", "--user", "0:0", "-v", f"{vname}:{mount}", image, "sh", "-c", check_script],
            capture=True,
            check=True,
        )


def infra_down_safe() -> None:
    # NEVER pass -v
    run_cmd(infra_compose_cmd(["--profile", "tools", "--profile", "postgres", "down"]))


def create_project_db(db_name: str, db_user: str, db_password: str) -> None:
    validate_sql_identifier(db_name, "database")
    validate_sql_identifier(db_user, "user")
    run_cmd([str(CREATE_DB_SCRIPT), db_name, db_user, db_password], capture=True, check=True)


def create_project_pg_db(db_name: str, db_user: str, db_password: str) -> None:
    validate_sql_identifier(db_name, "database")
    validate_sql_identifier(db_user, "user")
    run_cmd([str(CREATE_PG_DB_SCRIPT), db_name, db_user, db_password], capture=True, check=True)


def dump_database_gz(
    db_name: str,
    out_path: Path,
    *,
    db_engine: str = "mariadb",
    db_mode: str = "shared",
    container_name: str | None = None,
    db_user: str | None = None,
    db_password: str | None = None,
    db_root_password: str | None = None,
) -> None:
    validate_sql_identifier(db_name, "database")
    infra_env = read_env_file(INFRA_ENV)
    if db_engine == "postgres":
        target = container_name if (db_mode == "local" and container_name) else "dockerlab-postgres"
        pg_user = db_user or infra_env.get("POSTGRES_USER", "postgres")
        pg_pass = db_password or ("" if db_mode == "local" else infra_env.get("POSTGRES_PASSWORD", ""))
        if not pg_pass:
            raise RuntimeError("Database password missing for PostgreSQL dump.")
        dump_cmd = [
            "docker", "exec", "-e", f"PGPASSWORD={pg_pass}",
            target, "pg_dump",
            "--clean", "--if-exists", "--no-owner", "--no-privileges",
            "-U", pg_user, "-d", db_name,
        ]
        label = "pg_dump"
    elif db_engine == "mariadb":
        target = container_name if (db_mode == "local" and container_name) else "dockerlab-mariadb"
        root_pass = db_root_password if db_mode == "local" else infra_env.get("MARIADB_ROOT_PASSWORD", "")
        if not root_pass:
            src_label = "project .env (DB_ROOT_PASSWORD)" if db_mode == "local" else "infrastructure/.env"
            raise RuntimeError(f"MARIADB_ROOT_PASSWORD / DB_ROOT_PASSWORD missing from {src_label}.")
        dump_cmd = [
            "docker", "exec", "-e", f"MYSQL_PWD={root_pass}",
            target, "mariadb-dump", "-u", "root",
            "--single-transaction", "--routines", "--triggers", db_name,
        ]
        label = "mariadb-dump"
    else:
        raise ValueError(f"Unsupported db_engine for dump: '{db_engine}'")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(dump_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    tmp = out_path.with_suffix(out_path.suffix + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as raw_fh:
        with gzip.GzipFile(fileobj=raw_fh, mode="wb") as gz_fh:
            assert proc.stdout is not None
            for chunk in iter(lambda: proc.stdout.read(65536), b""):
                gz_fh.write(chunk)
    _, stderr = proc.communicate()
    if proc.returncode != 0:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"{label} failed ({proc.returncode}): {stderr.decode(errors='replace').strip()}")
    os.chmod(tmp, 0o600)
    os.replace(tmp, out_path)


def restore_database_file(
    db_name: str,
    dump_path: Path,
    *,
    db_engine: str = "mariadb",
    db_mode: str = "shared",
    container_name: str | None = None,
    db_user: str | None = None,
    db_password: str | None = None,
    db_root_password: str | None = None,
) -> None:
    """Stream either a plain `.sql` or gzipped `.sql.gz` dump into MariaDB/PostgreSQL (no password leaked)."""
    validate_sql_identifier(db_name, "database")
    if not dump_path.is_file():
        raise FileNotFoundError(f"Dump file not found: {dump_path}")
    infra_env = read_env_file(INFRA_ENV)
    if db_engine == "postgres":
        target = container_name if (db_mode == "local" and container_name) else "dockerlab-postgres"
        pg_user = db_user or infra_env.get("POSTGRES_USER", "postgres")
        pg_pass = db_password or ("" if db_mode == "local" else infra_env.get("POSTGRES_PASSWORD", ""))
        if not pg_pass:
            raise RuntimeError("Database password missing for PostgreSQL restore.")
        restore_cmd = [
            "docker", "exec", "-i", "-e", f"PGPASSWORD={pg_pass}",
            target, "psql", "-v", "ON_ERROR_STOP=1",
            "-U", pg_user, "-d", db_name,
        ]
        label = "psql restore"
    elif db_engine == "mariadb":
        target = container_name if (db_mode == "local" and container_name) else "dockerlab-mariadb"
        root_pass = db_root_password if db_mode == "local" else infra_env.get("MARIADB_ROOT_PASSWORD", "")
        if not root_pass:
            src_label = "project .env (DB_ROOT_PASSWORD)" if db_mode == "local" else "infrastructure/.env"
            raise RuntimeError(f"MARIADB_ROOT_PASSWORD / DB_ROOT_PASSWORD missing from {src_label}.")
        restore_cmd = [
            "docker", "exec", "-i", "-e", f"MYSQL_PWD={root_pass}",
            target, "mariadb", "-u", "root", db_name,
        ]
        label = "mariadb restore"
    else:
        raise ValueError(f"Unsupported db_engine for restore: '{db_engine}'")

    proc = subprocess.Popen(restore_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    opener = gzip.open(dump_path, "rb") if dump_path.name.endswith(".gz") else dump_path.open("rb")
    with opener as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            proc.stdin.write(chunk)
    proc.stdin.close()
    assert proc.stderr is not None
    stderr = proc.stderr.read()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"{label} failed ({proc.returncode}): {stderr.decode(errors='replace').strip()}")


def restore_database_gz(
    db_name: str,
    dump_path: Path,
    *,
    db_engine: str = "mariadb",
    db_mode: str = "shared",
    container_name: str | None = None,
    db_user: str | None = None,
    db_password: str | None = None,
    db_root_password: str | None = None,
) -> None:
    restore_database_file(
        db_name, dump_path,
        db_engine=db_engine, db_mode=db_mode, container_name=container_name,
        db_user=db_user, db_password=db_password, db_root_password=db_root_password,
    )


def compose_file_args(project_path: Path) -> list[str]:
    """Build explicit `-f` args honoring COMPOSE_FILE overlays (e.g., local-db) in project .env."""
    env = read_env_file(project_path / ".env")
    cf_env = (env.get("COMPOSE_FILE") or "").strip()
    args: list[str] = []
    if cf_env:
        sep = env.get("COMPOSE_PATH_SEPARATOR") or ":"
        dhome = env.get("DOCKERLAB_HOME") or str(DOCKERLAB_ROOT)
        for part in cf_env.split(sep):
            raw = part.strip().replace("${DOCKERLAB_HOME}", dhome)
            if not raw:
                continue
            p = Path(raw)
            resolved = p if p.is_absolute() else (project_path / p)
            args.extend(["-f", str(resolved)])
    if not args:
        args = ["-f", str(project_path / "compose.yml")]
    return args


def find_local_db_container(compose_project: str) -> str | None:
    """Return running/existing container name for the project's local `db` service."""
    for c in list_project_containers_by_label(compose_project):
        if c.get("service") == "db" and c.get("name"):
            return c["name"]
    return None


def local_db_status(compose_project: str) -> dict[str, str]:
    cname = find_local_db_container(compose_project)
    if not cname:
        return {"container": "", "status": "absent", "health": "none"}
    res = run_cmd(
        ["docker", "inspect", "-f", "{{.State.Status}}|{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}", cname],
        capture=True,
        check=False,
    )
    if res.returncode != 0:
        return {"container": cname, "status": "absent", "health": "none"}
    st, hl = res.stdout.strip().split("|", 1)
    return {"container": cname, "status": st, "health": hl}


def wait_for_local_db_healthy(compose_project: str, wait_seconds: int = 60) -> str:
    deadline = time.time() + wait_seconds
    last: dict[str, str] = {"container": "", "status": "absent", "health": "none"}
    while time.time() < deadline:
        last = local_db_status(compose_project)
        if last["health"] == "healthy" and last["container"]:
            return last["container"]
        time.sleep(1)
    raise RuntimeError(f"Local database service for '{compose_project}' did not become healthy in time (status={last['status']}, health={last['health']}).")


def remove_local_db_volume_safe(volume_name: str) -> bool:
    """Explicitly remove ONE per-project local DB volume (strictly refuses shared/cache volumes)."""
    v = (volume_name or "").strip()
    if not v:
        return False
    if v in PROTECTED_VOLUMES or not v.startswith(ALL_VOLUME_PREFIXES) or not v.endswith("_db_data"):
        raise ValueError(f"Refusing to remove non-project or protected volume '{v}'.")
    exists = run_cmd(["docker", "volume", "inspect", v], capture=True, check=False).returncode == 0
    if not exists:
        return False
    run_cmd(["docker", "volume", "rm", v], capture=True, check=True)
    return True


def list_php_compose_services(project_path: Path, profile: str | None) -> list[str]:
    """Return Compose service names in the active profile that use a `dockerlab/php:` image."""
    cmd = [
        "docker", "compose",
        *compose_file_args(project_path),
        "--project-directory", str(project_path),
        "--env-file", str(project_path / ".env"),
    ]
    if profile and profile != "none":
        for p in [x.strip() for x in profile.split(",") if x.strip()]:
            cmd.extend(["--profile", p])
    cmd.extend(["config", "--format", "json"])
    res = run_cmd(cmd, cwd=project_path, capture=True, check=False)
    if res.returncode != 0 or not res.stdout.strip():
        return []
    try:
        cfg = json.loads(res.stdout)
        out: list[str] = []
        for sname, smeta in (cfg.get("services") or {}).items():
            img = str((smeta or {}).get("image") or "")
            if img.startswith("dockerlab/php:"):
                out.append(str(sname))
        return sorted(out)
    except Exception:
        return []


def project_compose_cmd(project_path: Path, profile: str | None, args: list[str]) -> list[str]:
    cmd = [
        "docker", "compose",
        *compose_file_args(project_path),
        "--project-directory", str(project_path),
        "--env-file", str(project_path / ".env"),
    ]
    if profile and profile != "none":
        for p in [x.strip() for x in profile.split(",") if x.strip()]:
            cmd.extend(["--profile", p])
    cmd.extend(args)
    return cmd


def list_compose_profiles(project_path: Path, fallback_profiles: list[str] | None = None) -> list[str]:
    """Discover all Compose profiles dynamically (stack-agnostic: nginx, apache, vite, queue, worker, etc.)."""
    found: list[str] = []
    seen: set[str] = set()
    res = run_cmd(
        [
            "docker", "compose",
            *compose_file_args(project_path),
            "--project-directory", str(project_path),
            "--env-file", str(project_path / ".env"),
            "config", "--profiles",
        ],
        cwd=project_path,
        capture=True,
        check=False,
    )
    if res.returncode == 0:
        for line in res.stdout.splitlines():
            p = line.strip()
            if p and p not in seen:
                found.append(p)
                seen.add(p)
    for p in fallback_profiles or []:
        if p and p != "none" and p not in seen:
            found.append(p)
            seen.add(p)
    return found


def project_compose_cmd_all_profiles(
    project_path: Path,
    args: list[str],
    extra_profiles: list[str] | None = None,
) -> list[str]:
    cmd = [
        "docker", "compose",
        *compose_file_args(project_path),
        "--project-directory", str(project_path),
        "--env-file", str(project_path / ".env"),
    ]
    for p in list_compose_profiles(project_path, fallback_profiles=extra_profiles):
        cmd.extend(["--profile", p])
    cmd.extend(args)
    return cmd


def list_active_services_for_profile(project_path: Path, profile: str | None) -> set[str]:
    res = run_cmd(
        project_compose_cmd(project_path, profile, ["config", "--services"]),
        cwd=project_path,
        capture=True,
        check=False,
    )
    if res.returncode != 0:
        return set()
    return {line.strip() for line in res.stdout.splitlines() if line.strip()}


def list_project_containers_by_label(compose_project: str) -> list[dict[str, str]]:
    res = run_cmd(
        [
            "docker", "ps", "-a",
            "--filter", f"label=com.docker.compose.project={compose_project}",
            "--format", '{{.ID}}|{{.Names}}|{{.Label "com.docker.compose.service"}}|{{.State}}',
        ],
        capture=True,
        check=False,
    )
    out: list[dict[str, str]] = []
    if res.returncode == 0:
        for line in res.stdout.splitlines():
            if not line.strip():
                continue
            parts = line.split("|", 3)
            if len(parts) == 4:
                out.append({"id": parts[0], "name": parts[1], "service": parts[2], "state": parts[3]})
    return out


def network_exists(network_name: str) -> bool:
    return run_cmd(["docker", "network", "inspect", network_name], capture=True, check=False).returncode == 0


def verify_project_torn_down(compose_project: str, edge_network: str) -> None:
    """Ensure NO containers or edge network remain after archive/delete (never emit fake [OK])."""
    leftover = list_project_containers_by_label(compose_project)
    net_left = network_exists(edge_network)
    errors: list[str] = []
    if leftover:
        names = ", ".join(c["name"] for c in leftover)
        errors.append(f"remaining container(s): {names}")
    if net_left:
        errors.append(f"edge network still exists: {edge_network}")
    if errors:
        raise RuntimeError(f"Teardown verification failed for '{compose_project}': " + "; ".join(errors))


def check_runtime_extensions(
    project_path: Path,
    profile: str | None,
    service: str,
    check_cmd: str,
    required_extensions: list[str],
) -> list[str]:
    if not required_extensions or not check_cmd:
        return []
    res = run_cmd(
        project_compose_cmd(project_path, profile, ["exec", "-T", service, "sh", "-c", check_cmd]),
        cwd=project_path,
        capture=True,
        check=False,
    )
    if res.returncode != 0:
        return list(required_extensions)
    installed = {line.strip().lower() for line in res.stdout.splitlines() if line.strip() and not line.strip().startswith("[")}
    return [ext for ext in required_extensions if ext.lower() not in installed]


def inspect_compose_containers(project_path: Path, profile: str | None) -> list[dict[str, Any]]:
    args = ["ps", "-a", "--format", "json"]
    cmd = [
        "docker", "compose",
        *compose_file_args(project_path),
        "--project-directory", str(project_path),
        "--env-file", str(project_path / ".env"),
    ]
    if profile and profile != "none":
        for p in [x.strip() for x in profile.split(",") if x.strip()]:
            cmd.extend(["--profile", p])
    cmd.extend(args)
    res = run_cmd(cmd, cwd=project_path, capture=True, check=False)
    if res.returncode != 0 or not res.stdout.strip():
        return []
    rows: list[dict[str, Any]] = []
    text = res.stdout.strip()
    if text.startswith("["):
        rows = json.loads(text)
    else:
        for line in text.splitlines():
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def list_cleanup_candidates() -> dict[str, list[dict[str, str]]]:
    """Identify ONLY ephemeral DockerLab-managed containers, empty edge networks, and dangling images."""
    containers: list[dict[str, str]] = []
    res = run_cmd(
        ["docker", "ps", "-a", "--filter", "label=com.dockerlab.managed=true", "--filter", "status=exited", "--format", "{{.ID}}|{{.Names}}|{{.Image}}|{{.Status}}"],
        capture=True,
        check=False,
    )
    if res.returncode == 0:
        for line in res.stdout.splitlines():
            if not line.strip():
                continue
            cid, name, img, status = line.split("|", 3)
            if name in INFRA_CONTAINER_NAMES:
                continue
            containers.append({"id": cid, "name": name, "image": img, "status": status})

    networks: list[dict[str, str]] = []
    nres = run_cmd(
        ["docker", "network", "ls", "--filter", "label=com.dockerlab.managed=true", "--filter", "label=com.dockerlab.role=edge", "--format", "{{.ID}}|{{.Name}}"],
        capture=True,
        check=False,
    )
    if nres.returncode == 0:
        for line in nres.stdout.splitlines():
            if not line.strip():
                continue
            nid, name = line.split("|", 1)
            if not name.startswith(ALL_EDGE_NETWORK_PREFIXES):
                continue
            ires = run_cmd(["docker", "network", "inspect", name, "-f", "{{len .Containers}}"], capture=True, check=False)
            if ires.returncode == 0 and ires.stdout.strip() == "0":
                networks.append({"id": nid, "name": name})

    dangling: list[dict[str, str]] = []
    dres = run_cmd(
        ["docker", "images", "-f", "dangling=true", "--format", "{{.ID}}|{{.Size}}"],
        capture=True,
        check=False,
    )
    if dres.returncode == 0:
        for line in dres.stdout.splitlines():
            if not line.strip():
                continue
            iid, size = line.split("|", 1)
            dangling.append({"id": iid, "size": size})

    return {"containers": containers, "networks": networks, "dangling_images": dangling}


def list_tagged_local_images() -> list[dict[str, str]]:
    """Return all non-dangling tagged local images (repo:tag, id, size)."""
    res = run_cmd(
        ["docker", "images", "--format", "{{.Repository}}:{{.Tag}}|{{.ID}}|{{.Size}}"],
        capture=True,
        check=False,
    )
    out: list[dict[str, str]] = []
    if res.returncode == 0:
        for line in res.stdout.splitlines():
            s = line.strip()
            if not s or "<none>" in s:
                continue
            ref, iid, size = s.split("|", 2)
            out.append({"ref": ref, "id": iid, "size": size})
    return out


def is_legacy_baked_web_project(project_path: Path, service_name: str) -> bool:
    """Detect older projects whose compose.yml uses baked dockerlab/{nginx,apache}:stable images."""
    compose_path = project_path / "compose.yml"
    if not compose_path.is_file():
        return True
    res = run_cmd(
        ["docker", "compose", *compose_file_args(project_path), "--project-directory", str(project_path),
         "--env-file", str(project_path / ".env"), "--profile", service_name, "config", "--format", "json"],
        cwd=project_path,
        capture=True,
        check=False,
    )
    if res.returncode != 0 or not res.stdout.strip():
        return True
    try:
        cfg = json.loads(res.stdout)
        svc = (cfg.get("services") or {}).get(service_name) or {}
        img = str(svc.get("image") or "")
        if img.startswith("dockerlab/nginx:") or img.startswith("dockerlab/apache:"):
            return True
        vols = svc.get("volumes") or []
        has_base_mount = any(
            "/infrastructure/" in str(v.get("source") if isinstance(v, dict) else v)
            for v in vols
        )
        return not has_base_mount
    except Exception:
        return True


def run_web_config_test(
    project_path: Path,
    service_name: str,
    target_image: str,
    *,
    edge_network: str | None = None,
) -> tuple[bool, str]:
    """Config Test Gate: run `nginx -t` / `httpd -t` in a temp container using exact project mounts."""
    compose_path = project_path / "compose.yml"
    env_path = project_path / ".env"
    res = run_cmd(
        ["docker", "compose", *compose_file_args(project_path), "--project-directory", str(project_path),
         "--env-file", str(env_path), "--profile", service_name, "config", "--format", "json"],
        cwd=project_path,
        capture=True,
        check=False,
    )
    if res.returncode != 0 or not res.stdout.strip():
        return False, f"Failed to render compose config for '{service_name}': {(res.stderr or '').strip()}"
    cfg = json.loads(res.stdout)
    svc = (cfg.get("services") or {}).get(service_name) or {}
    vols = svc.get("volumes") or []

    docker_cmd = ["docker", "run", "--rm"]
    if edge_network and network_exists(edge_network):
        docker_cmd.extend(["--network", edge_network])
    for v in vols:
        if isinstance(v, dict) and v.get("type") == "bind" and v.get("source") and v.get("target"):
            mode = ":ro" if v.get("read_only") else ""
            docker_cmd.extend(["-v", f"{v['source']}:{v['target']}{mode}"])
    test_cmd = ["nginx", "-t"] if service_name == "nginx" else ["httpd", "-t"]
    docker_cmd.extend([target_image, *test_cmd])

    tres = run_cmd(docker_cmd, cwd=project_path, capture=True, check=False)
    output = ((tres.stdout or "") + "\n" + (tres.stderr or "")).strip()
    return (tres.returncode == 0), output
