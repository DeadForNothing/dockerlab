"""Atomic local project registry (~/.dockerlab/projects.json) with cross-stack port collision checks."""

from __future__ import annotations

import fcntl
import json
import os
import socket
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import INFRA_SERVICES_JSON, REGISTRY_PATH

# Reserved DockerLab shared infrastructure ports (never auto-allocate to projects)
DEFAULT_RESERVED_INFRA_PORTS = {3306, 5432, 6379, 8082, 8088, 8091, 8443, 8444}


def _reserved_infra_ports() -> set[int]:
    ports = set(DEFAULT_RESERVED_INFRA_PORTS)
    if INFRA_SERVICES_JSON.is_file():
        try:
            meta = json.loads(INFRA_SERVICES_JSON.read_text(encoding="utf-8"))
            for svc in (meta.get("services") or {}).values():
                if isinstance(svc, dict) and isinstance(svc.get("port"), int):
                    ports.add(svc["port"])
        except Exception:
            pass
    return ports


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _lock_path(reg_path: Path) -> Path:
    return reg_path.with_suffix(".lock")


def load_registry(reg_path: Path | None = None) -> dict[str, Any]:
    path = reg_path or REGISTRY_PATH
    if not path.is_file():
        return {"schema_version": 1, "projects": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("projects"), dict):
        raise ValueError(f"Corrupt registry file: {path}")
    return data


def save_registry_atomic(data: dict[str, Any], reg_path: Path | None = None) -> None:
    path = reg_path or REGISTRY_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_file = _lock_path(path)
    with open(lock_file, "a+", encoding="utf-8") as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
        tmp = path.with_suffix(".json.tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, indent=2, sort_keys=True, ensure_ascii=False)
            fh.write("\n")
        os.replace(tmp, path)
        fcntl.flock(lf.fileno(), fcntl.LOCK_UN)


def get_project(name: str, reg_path: Path | None = None) -> dict[str, Any] | None:
    return load_registry(reg_path)["projects"].get(name)


def upsert_project(entry: dict[str, Any], reg_path: Path | None = None) -> None:
    name = entry["name"]
    data = load_registry(reg_path)
    data["projects"][name] = entry
    save_registry_atomic(data, reg_path)


def remove_project(name: str, reg_path: Path | None = None) -> None:
    data = load_registry(reg_path)
    if name in data["projects"]:
        del data["projects"][name]
        save_registry_atomic(data, reg_path)


def used_registry_ports(exclude_project: str | None = None, reg_path: Path | None = None) -> dict[int, str]:
    used: dict[int, str] = {}
    for pname, meta in load_registry(reg_path)["projects"].items():
        if exclude_project and pname == exclude_project:
            continue
        ports = meta.get("ports") or {}
        if isinstance(ports, dict):
            for port in ports.values():
                if isinstance(port, int) and port > 0:
                    used[port] = pname
    return used


def _docker_published_ports() -> set[int]:
    import re, subprocess
    ports: set[int] = set()
    try:
        res = subprocess.run(
            ["docker", "ps", "--format", "{{.Ports}}"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, check=False,
        )
        if res.returncode == 0:
            for m in re.finditer(r":(\d+)->", res.stdout):
                ports.add(int(m.group(1)))
    except Exception:
        pass
    return ports


def _wsl_listening_ports() -> set[int]:
    """Read local TCP LISTEN ports via `ss` (fast, catches stalled listeners that return EAGAIN)."""
    import re, subprocess
    ports: set[int] = set()
    try:
        res = subprocess.run(
            ["ss", "-tlnH"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, check=False,
        )
        if res.returncode == 0:
            for line in res.stdout.splitlines():
                parts = line.split()
                if len(parts) >= 4:
                    m = re.search(r":(\d+)$", parts[3])
                    if m:
                        ports.add(int(m.group(1)))
    except Exception:
        pass
    return ports


def is_host_port_free(port: int, host: str = "127.0.0.1", _busy_ports: set[int] | None = None) -> bool:
    busy = _busy_ports if _busy_ports is not None else (_docker_published_ports() | _wsl_listening_ports())
    if port in busy:
        return False
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(0.2)
    try:
        # Avoid bind() + SO_REUSEADDR which can briefly race with Docker Desktop's WSL2 port forwarder.
        # _wsl_listening_ports() already catches stalled WSL listeners; connect_ex()==0 catches Windows-only listeners.
        return sock.connect_ex((host, port)) != 0
    finally:
        sock.close()


def check_port_available(
    port: int,
    exclude_project: str | None = None,
    reg_path: Path | None = None,
    check_host: bool = True,
    _busy_ports: set[int] | None = None,
) -> tuple[bool, str]:
    if not (1024 <= port <= 65535):
        return False, f"port {port} outside unprivileged range 1024-65535"
    used = used_registry_ports(exclude_project=exclude_project, reg_path=reg_path)
    if port in used:
        return False, f"port {port} reserved in registry by project '{used[port]}'"
    if check_host and not is_host_port_free(port, _busy_ports=_busy_ports):
        return False, f"port {port} is already bound on 127.0.0.1"
    return True, "ok"


def allocate_free_port(
    preferred: int,
    already_chosen: set[int] | None = None,
    exclude_project: str | None = None,
    reg_path: Path | None = None,
    check_host: bool = True,
) -> int:
    taken = set(already_chosen or ()) | _reserved_infra_ports()
    busy_ports = (_docker_published_ports() | _wsl_listening_ports()) if check_host else set()
    candidate = max(preferred, 1024)
    for _ in range(500):
        if candidate not in taken:
            ok, _ = check_port_available(
                candidate,
                exclude_project=exclude_project,
                reg_path=reg_path,
                check_host=check_host,
                _busy_ports=busy_ports,
            )
            if ok:
                return candidate
        candidate += 1
    raise RuntimeError(f"Could not find a free port starting from {preferred}.")
