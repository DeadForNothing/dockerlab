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

from .config import CREATE_DB_SCRIPT, INFRA_COMPOSE, INFRA_ENV, read_env_file, validate_sql_identifier

INFRA_CONTAINER_NAMES = {"dockerlab-mariadb", "dockerlab-redis", "dockerlab-phpmyadmin"}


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


def ensure_infra_up(tools: bool = False, wait_seconds: int = 45) -> dict[str, dict[str, str]]:
    # Ensure external dockerlab-services network exists
    if run_cmd(["docker", "network", "inspect", "dockerlab-services"], capture=True, check=False).returncode != 0:
        run_cmd([
            "docker", "network", "create", "--driver", "bridge",
            "--label", "com.dockerlab.managed=true",
            "--label", "com.dockerlab.role=shared-services",
            "dockerlab-services",
        ])
    args = ["--profile", "tools", "up", "-d"] if tools else ["up", "-d"]
    run_cmd(infra_compose_cmd(args))
    deadline = time.time() + wait_seconds
    while time.time() < deadline:
        st = infra_status()
        mdb_ok = st["dockerlab-mariadb"]["health"] == "healthy"
        rds_ok = st["dockerlab-redis"]["health"] == "healthy"
        pma_ok = (not tools) or st["dockerlab-phpmyadmin"]["status"] == "running"
        if mdb_ok and rds_ok and pma_ok:
            return st
        time.sleep(1)
    raise RuntimeError("Shared infrastructure services did not become healthy in time.")


def infra_down_safe() -> None:
    # NEVER pass -v
    run_cmd(infra_compose_cmd(["--profile", "tools", "down"]))


def create_project_db(db_name: str, db_user: str, db_password: str) -> None:
    validate_sql_identifier(db_name, "database")
    validate_sql_identifier(db_user, "user")
    run_cmd([str(CREATE_DB_SCRIPT), db_name, db_user, db_password], capture=True, check=True)


def dump_database_gz(db_name: str, out_path: Path) -> None:
    validate_sql_identifier(db_name, "database")
    infra_env = read_env_file(INFRA_ENV)
    root_pass = infra_env.get("MARIADB_ROOT_PASSWORD", "")
    if not root_pass:
        raise RuntimeError("MARIADB_ROOT_PASSWORD missing from infrastructure/.env.")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        [
            "docker", "exec", "-e", f"MYSQL_PWD={root_pass}",
            "dockerlab-mariadb", "mariadb-dump", "-u", "root",
            "--single-transaction", "--routines", "--triggers", db_name,
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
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
        raise RuntimeError(f"mariadb-dump failed ({proc.returncode}): {stderr.decode(errors='replace').strip()}")
    os.chmod(tmp, 0o600)
    os.replace(tmp, out_path)


def restore_database_gz(db_name: str, dump_path: Path) -> None:
    validate_sql_identifier(db_name, "database")
    if not dump_path.is_file():
        raise FileNotFoundError(f"Dump file not found: {dump_path}")
    infra_env = read_env_file(INFRA_ENV)
    root_pass = infra_env.get("MARIADB_ROOT_PASSWORD", "")
    if not root_pass:
        raise RuntimeError("MARIADB_ROOT_PASSWORD missing from infrastructure/.env.")
    proc = subprocess.Popen(
        ["docker", "exec", "-i", "-e", f"MYSQL_PWD={root_pass}", "dockerlab-mariadb", "mariadb", "-u", "root", db_name],
        stdin=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert proc.stdin is not None
    with gzip.open(dump_path, "rb") as gz_fh:
        for chunk in iter(lambda: gz_fh.read(65536), b""):
            proc.stdin.write(chunk)
    proc.stdin.close()
    assert proc.stderr is not None
    stderr = proc.stderr.read()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"mariadb restore failed ({proc.returncode}): {stderr.decode(errors='replace').strip()}")


def project_compose_cmd(project_path: Path, profile: str | None, args: list[str]) -> list[str]:
    cmd = ["docker", "compose", "-f", str(project_path / "compose.yml"), "--env-file", str(project_path / ".env")]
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
        ["docker", "compose", "-f", str(project_path / "compose.yml"), "--env-file", str(project_path / ".env"), "config", "--profiles"],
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
    cmd = ["docker", "compose", "-f", str(project_path / "compose.yml"), "--env-file", str(project_path / ".env")]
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
    # Check across all profiles if none supplied so stopped containers are always seen
    cmd = ["docker", "compose", "-f", str(project_path / "compose.yml"), "--env-file", str(project_path / ".env")]
    if profile and profile != "none":
        cmd.extend(["--profile", profile])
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
